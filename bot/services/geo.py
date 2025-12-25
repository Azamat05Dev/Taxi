"""
Geolokatsiya xizmatlari
"""
import math
from typing import Optional, Tuple, List
from dataclasses import dataclass
import aiohttp
from geopy.distance import geodesic
from loguru import logger


@dataclass
class GeoPoint:
    """Geografik nuqta"""
    lat: float
    lon: float
    address: Optional[str] = None


@dataclass
class AddressInfo:
    """Manzil ma'lumotlari"""
    display_name: str
    city: Optional[str] = None
    district: Optional[str] = None
    street: Optional[str] = None
    house_number: Optional[str] = None


class GeoService:
    """Geolokatsiya xizmatlari"""
    
    NOMINATIM_URL = "https://nominatim.openstreetmap.org"
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """HTTP sessiya olish"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                headers={"User-Agent": "ManzildenManzilge-Bot/1.0"}
            )
        return self.session
    
    async def close(self):
        """Sessiyani yopish"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    @staticmethod
    def calculate_distance(point1: GeoPoint, point2: GeoPoint) -> float:
        """
        Ikki nuqta orasidagi masofani hisoblash (km)
        
        Args:
            point1: Birinchi nuqta
            point2: Ikkinchi nuqta
            
        Returns:
            Masofa (km)
        """
        return geodesic(
            (point1.lat, point1.lon),
            (point2.lat, point2.lon)
        ).kilometers
    
    @staticmethod
    def calculate_distance_simple(
        lat1: float, lon1: float,
        lat2: float, lon2: float
    ) -> float:
        """
        Oddiy masofa hisoblash (Haversine formula)
        
        Returns:
            Masofa (km)
        """
        R = 6371  # Yer radiusi (km)
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (
            math.sin(delta_lat / 2) ** 2 +
            math.cos(lat1_rad) * math.cos(lat2_rad) * 
            math.sin(delta_lon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    async def reverse_geocode(
        self, 
        lat: float, 
        lon: float,
        language: str = "uz"
    ) -> Optional[AddressInfo]:
        """
        Koordinatalardan manzilni aniqlash
        
        Args:
            lat: Kenglik
            lon: Uzunlik
            language: Til (uz, ru, en)
            
        Returns:
            Manzil ma'lumotlari
        """
        try:
            session = await self._get_session()
            
            params = {
                "lat": lat,
                "lon": lon,
                "format": "json",
                "accept-language": language,
                "addressdetails": 1
            }
            
            async with session.get(
                f"{self.NOMINATIM_URL}/reverse",
                params=params
            ) as response:
                if response.status != 200:
                    logger.error(f"Geocoding xatolik: {response.status}")
                    return None
                
                data = await response.json()
                
                address = data.get("address", {})
                
                return AddressInfo(
                    display_name=data.get("display_name", ""),
                    city=address.get("city") or address.get("town") or address.get("village"),
                    district=address.get("suburb") or address.get("district"),
                    street=address.get("road"),
                    house_number=address.get("house_number")
                )
                
        except Exception as e:
            logger.error(f"Reverse geocoding xatolik: {e}")
            return None
    
    async def geocode(
        self,
        address: str,
        language: str = "uz"
    ) -> Optional[GeoPoint]:
        """
        Manzildan koordinatalarni aniqlash
        
        Args:
            address: Manzil matni
            language: Til
            
        Returns:
            GeoPoint yoki None
        """
        try:
            session = await self._get_session()
            
            params = {
                "q": address,
                "format": "json",
                "accept-language": language,
                "limit": 1,
                "countrycodes": "uz"  # Faqat O'zbekiston
            }
            
            async with session.get(
                f"{self.NOMINATIM_URL}/search",
                params=params
            ) as response:
                if response.status != 200:
                    return None
                
                data = await response.json()
                
                if not data:
                    return None
                
                result = data[0]
                return GeoPoint(
                    lat=float(result["lat"]),
                    lon=float(result["lon"]),
                    address=result.get("display_name")
                )
                
        except Exception as e:
            logger.error(f"Geocoding xatolik: {e}")
            return None
    
    async def search_places(
        self,
        query: str,
        center_lat: float,
        center_lon: float,
        radius_km: float = 50,
        limit: int = 5
    ) -> List[GeoPoint]:
        """
        Joylarni qidirish
        
        Args:
            query: Qidiruv so'zi
            center_lat: Markaz kenglik
            center_lon: Markaz uzunlik
            radius_km: Radius (km)
            limit: Natijalar soni
            
        Returns:
            Topilgan joylar ro'yxati
        """
        try:
            session = await self._get_session()
            
            # Bounding box hisoblash
            delta = radius_km / 111  # 1 daraja ≈ 111 km
            
            params = {
                "q": query,
                "format": "json",
                "limit": limit,
                "bounded": 1,
                "viewbox": f"{center_lon - delta},{center_lat - delta},{center_lon + delta},{center_lat + delta}"
            }
            
            async with session.get(
                f"{self.NOMINATIM_URL}/search",
                params=params
            ) as response:
                if response.status != 200:
                    return []
                
                data = await response.json()
                
                return [
                    GeoPoint(
                        lat=float(item["lat"]),
                        lon=float(item["lon"]),
                        address=item.get("display_name")
                    )
                    for item in data
                ]
                
        except Exception as e:
            logger.error(f"Place search xatolik: {e}")
            return []
    
    @staticmethod
    def format_address_short(address_info: AddressInfo) -> str:
        """Qisqa manzil formati"""
        parts = []
        
        if address_info.street:
            if address_info.house_number:
                parts.append(f"{address_info.street}, {address_info.house_number}")
            else:
                parts.append(address_info.street)
        
        if address_info.district:
            parts.append(address_info.district)
        
        if address_info.city:
            parts.append(address_info.city)
        
        return ", ".join(parts) if parts else address_info.display_name


# Global instance
geo_service = GeoService()
