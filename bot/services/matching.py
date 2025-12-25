"""
Haydovchi topish va tayinlash xizmati
"""
from typing import List, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import Driver, Order
from bot.database.models.driver import DriverStatus
from bot.services.geo import GeoService


@dataclass
class NearbyDriver:
    """Yaqin atrofdagi haydovchi"""
    driver: Driver
    distance_km: float
    estimated_arrival_min: int


class MatchingService:
    """Buyurtma uchun haydovchi topish xizmati"""
    
    # Tezlik taxmini (km/soat)
    AVERAGE_SPEED_KMH = 30
    
    # Maksimal qidirish radiusi (km)
    MAX_SEARCH_RADIUS = 15
    
    @classmethod
    async def find_nearby_drivers(
        cls,
        session: AsyncSession,
        pickup_lat: float,
        pickup_lon: float,
        car_class: str = "economy",
        max_distance_km: float = 10,
        limit: int = 10
    ) -> List[NearbyDriver]:
        """
        Yaqin atrofdagi mavjud haydovchilarni topish
        
        Args:
            session: Database sessiya
            pickup_lat: Buyurtma joylashuvi (kenglik)
            pickup_lon: Buyurtma joylashuvi (uzunlik)
            car_class: Mashina sinfi
            max_distance_km: Maksimal masofa
            limit: Natiijalar soni
            
        Returns:
            Yaqin haydovchilar ro'yxati (masofaga qarab tartiblangan)
        """
        # Mavjud haydovchilarni olish (GPS bo'lmasa ham)
        query = select(Driver).where(
            and_(
                Driver.status == DriverStatus.APPROVED,
                Driver.is_online == True,
                Driver.is_busy == False
            )
        )
        
        # Mashina sinfi bo'yicha filtrlash
        if car_class != "economy":
            query = query.where(Driver.car_class == car_class)
        
        result = await session.execute(query)
        drivers = result.scalars().all()
        
        # DEBUG: Haydovchilar sonini chiqarish
        print(f"🔍 DEBUG: Topilgan haydovchilar soni: {len(drivers)}")
        for d in drivers:
            print(f"  - {d.full_name}: online={d.is_online}, busy={d.is_busy}, status={d.status}")
        
        # Masofani hisoblash va filtrlash
        nearby_drivers = []
        
        # Nukus markazi (default joylashuv)
        DEFAULT_LAT = 42.4619
        DEFAULT_LON = 59.6166
        
        for driver in drivers:
            # Haydovchi joylashuvi (yoki default)
            driver_lat = driver.current_lat if driver.current_lat else DEFAULT_LAT
            driver_lon = driver.current_lon if driver.current_lon else DEFAULT_LON
            
            distance = GeoService.calculate_distance_simple(
                pickup_lat, pickup_lon,
                driver_lat, driver_lon
            )
            
            # Haydovchining max_distance sozlamasini hisobga olish
            effective_max = min(max_distance_km, driver.max_distance or 15)
            
            print(f"  📍 {driver.full_name}: distance={distance:.2f}km, max_allowed={effective_max}km")
            
            if distance <= effective_max:
                # Yetib kelish vaqtini hisoblash (daqiqada)
                arrival_time = int((distance / cls.AVERAGE_SPEED_KMH) * 60)
                arrival_time = max(arrival_time, 3)  # Minimal 3 daqiqa
                
                nearby_drivers.append(NearbyDriver(
                    driver=driver,
                    distance_km=round(distance, 2),
                    estimated_arrival_min=arrival_time
                ))
        
        print(f"✅ DEBUG: Yaqin haydovchilar: {len(nearby_drivers)}")
        
        # Masofaga qarab tartiblash
        nearby_drivers.sort(key=lambda x: x.distance_km)
        
        return nearby_drivers[:limit]
    
    @classmethod
    async def find_best_driver(
        cls,
        session: AsyncSession,
        pickup_lat: float,
        pickup_lon: float,
        car_class: str = "economy"
    ) -> Optional[NearbyDriver]:
        """
        Eng yaxshi haydovchini topish
        
        Tanlash mezonlari:
        1. Masofa (yaqinroq = yaxshiroq)
        2. Reyting
        3. Sayohatlar soni
        """
        nearby = await cls.find_nearby_drivers(
            session=session,
            pickup_lat=pickup_lat,
            pickup_lon=pickup_lon,
            car_class=car_class,
            max_distance_km=cls.MAX_SEARCH_RADIUS,
            limit=20
        )
        
        if not nearby:
            return None
        
        # Ball hisoblash
        def calculate_score(nd: NearbyDriver) -> float:
            # Masofa balli (yaqinroq = yuqoriroq)
            distance_score = 1 / (1 + nd.distance_km)
            
            # Reyting balli
            rating_score = nd.driver.rating / 5.0
            
            # Tajriba balli
            trips = nd.driver.total_trips
            experience_score = min(trips / 100, 1.0)
            
            # Og'irliklar
            return (
                distance_score * 0.5 +
                rating_score * 0.3 +
                experience_score * 0.2
            )
        
        # Eng yuqori ballga ega haydovchini tanlash
        nearby.sort(key=calculate_score, reverse=True)
        
        return nearby[0]
    
    @classmethod
    async def assign_driver_to_order(
        cls,
        session: AsyncSession,
        order: Order,
        driver: Driver
    ) -> bool:
        """
        Haydovchini buyurtmaga tayinlash
        
        Returns:
            True agar muvaffaqiyatli bo'lsa
        """
        try:
            order.driver_id = driver.id
            order.status = "accepted"
            order.accepted_at = datetime.utcnow()
            
            driver.is_busy = True
            
            await session.commit()
            return True
            
        except Exception:
            await session.rollback()
            return False
    
    @classmethod
    async def get_driver_current_order(
        cls,
        session: AsyncSession,
        driver_id: int
    ) -> Optional[Order]:
        """Haydovchining joriy buyurtmasini olish"""
        query = select(Order).where(
            and_(
                Order.driver_id == driver_id,
                Order.status.in_(["accepted", "arrived", "in_progress"])
            )
        ).order_by(Order.created_at.desc())
        
        result = await session.execute(query)
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_pending_orders_for_driver(
        cls,
        session: AsyncSession,
        driver: Driver,
        limit: int = 10
    ) -> List[Order]:
        """Haydovchi uchun mavjud buyurtmalarni olish"""
        if not driver.current_lat or not driver.current_lon:
            return []
        
        # Kutilayotgan buyurtmalarni olish
        query = select(Order).where(
            Order.status == "searching"
        ).order_by(Order.created_at.asc())
        
        result = await session.execute(query)
        orders = result.scalars().all()
        
        # Masofani tekshirish va filtrlash
        nearby_orders = []
        
        for order in orders:
            distance = GeoService.calculate_distance_simple(
                driver.current_lat, driver.current_lon,
                order.pickup_lat, order.pickup_lon
            )
            
            if distance <= driver.max_distance:
                nearby_orders.append((order, distance))
        
        # Masofaga qarab tartiblash
        nearby_orders.sort(key=lambda x: x[1])
        
        return [order for order, _ in nearby_orders[:limit]]
