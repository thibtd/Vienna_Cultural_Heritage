from pydantic import BaseModel, field_validator
from typing import Optional 
from datetime import datetime
import neo4j.time

class Person(BaseModel):
    """
    an Austrian artist
    """
    name: str 
    dob: datetime

    @field_validator('dob', mode='before')
    @classmethod
    def convert_neo4j_datetime(cls, value):
        # This validator runs BEFORE Pydantic tries its own validation
        if isinstance(value, neo4j.time.DateTime):
            return value.to_native()
        return value


class Place(BaseModel):
    """
    a location
    """
    name:str
    buildingType:Optional[str]=None
    district:Optional[str]=None

class ArtPiece(BaseModel):
    """
    a piece of art 
    """
    name:str 
    genre:Optional[str]=None
    creator:Optional[Person]=None
    location:Optional[Place]=None
