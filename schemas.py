from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Episodes(BaseModel):
    npc_id: int
    episode_title: str
    episode_content: Optional[str]=None
    episode_order: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadEpisodes(BaseModel):
    npc_id: int
    episode_title: str
    episode_content: Optional[str]=None
    episode_order: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Npcs(BaseModel):
    npc_name: str
    portrait_url: Optional[str]=None
    backstory: Optional[str]=None
    required_traits: Optional[str]=None
    compatibility_score: Optional[Union[int, float]]=None
    match_status: Optional[str]=None
    queue_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadNpcs(BaseModel):
    npc_name: str
    portrait_url: Optional[str]=None
    backstory: Optional[str]=None
    required_traits: Optional[str]=None
    compatibility_score: Optional[Union[int, float]]=None
    match_status: Optional[str]=None
    queue_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserEpisodeProgress(BaseModel):
    user_id: int
    episode_id: int
    completion_status: str
    choices_made: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserEpisodeProgress(BaseModel):
    user_id: int
    episode_id: int
    completion_status: str
    choices_made: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: int
    profile_name: str
    chosen_zodiac: str
    selected_traits: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: int
    profile_name: str
    chosen_zodiac: str
    selected_traits: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostNpcs(BaseModel):
    npc_name: str = Field(..., max_length=100)
    portrait_url: Optional[str]=None
    backstory: Optional[str]=None
    required_traits: Optional[str]=None
    compatibility_score: Optional[Union[int, float]]=None
    match_status: Optional[str]=None
    queue_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEpisodes(BaseModel):
    npc_id: Union[int, float] = Field(...)
    episode_title: str = Field(..., max_length=200)
    episode_content: Optional[str]=None
    episode_order: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEpisodesId(BaseModel):
    id: str = Field(..., max_length=100)
    npc_id: Union[int, float] = Field(...)
    episode_title: str = Field(..., max_length=200)
    episode_content: Optional[str]=None
    episode_order: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: Union[int, float] = Field(...)
    profile_name: str = Field(..., max_length=100)
    chosen_zodiac: str = Field(..., max_length=20)
    selected_traits: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    profile_name: str = Field(..., max_length=100)
    chosen_zodiac: str = Field(..., max_length=20)
    selected_traits: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNpcsId(BaseModel):
    id: str = Field(..., max_length=100)
    npc_name: str = Field(..., max_length=100)
    portrait_url: Optional[str]=None
    backstory: Optional[str]=None
    required_traits: Optional[str]=None
    compatibility_score: Optional[Union[int, float]]=None
    match_status: Optional[str]=None
    queue_order: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserEpisodeProgress(BaseModel):
    user_id: Union[int, float] = Field(...)
    episode_id: Union[int, float] = Field(...)
    completion_status: str = Field(..., max_length=50)
    choices_made: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserEpisodeProgressId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    episode_id: Union[int, float] = Field(...)
    completion_status: str = Field(..., max_length=50)
    choices_made: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetNpcsIdQueryParams(BaseModel):
    """Query parameter validation for get_npcs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEpisodesIdQueryParams(BaseModel):
    """Query parameter validation for get_episodes_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEpisodesIdQueryParams(BaseModel):
    """Query parameter validation for delete_episodes_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserEpisodeProgressIdQueryParams(BaseModel):
    """Query parameter validation for get_user_episode_progress_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNpcsIdQueryParams(BaseModel):
    """Query parameter validation for delete_npcs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserEpisodeProgressIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_episode_progress_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
