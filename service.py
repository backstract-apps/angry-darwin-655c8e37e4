from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def get_npcs(
    request: Request,
    db: Session,
):

    query = db.query(models.Npcs)

    npcs_all = query.all()
    npcs_all = [new_data.to_dict() for new_data in npcs_all] if npcs_all else npcs_all

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"npcs_all": npcs_all},
    }
    return res


async def get_npcs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Npcs)
    query = query.filter(and_(models.Npcs.id == id))

    npcs_one = query.first()

    npcs_one = (
        (npcs_one.to_dict() if hasattr(npcs_one, "to_dict") else vars(npcs_one))
        if npcs_one
        else npcs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"npcs_one": npcs_one},
    }
    return res


async def post_npcs(
    request: Request,
    db: Session,
    raw_data: schemas.PostNpcs,
):
    npc_name: str = raw_data.npc_name
    portrait_url: str = raw_data.portrait_url
    backstory: str = raw_data.backstory
    required_traits: str = raw_data.required_traits
    compatibility_score: Union[int, float] = raw_data.compatibility_score
    match_status: str = raw_data.match_status
    queue_order: Union[int, float] = raw_data.queue_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "npc_name": npc_name,
        "backstory": backstory,
        "queue_order": queue_order,
        "match_status": match_status,
        "portrait_url": portrait_url,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "required_traits": required_traits,
        "compatibility_score": compatibility_score,
    }
    new_npcs = models.Npcs(**record_to_be_added)
    db.add(new_npcs)
    db.commit()
    db.refresh(new_npcs)
    npcs_inserted_record = new_npcs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"npcs_inserted_record": npcs_inserted_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJtYWRodXYua3Jpc2hAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiN2Q3ZjVkYmE5ZjJkNDUxZTllYTgwZDhiN2M4MTBmMTEiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiTWFkaHV2YW50aGlrIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgzNDM3NTQwLCAiZXhwaXJ5X3RpbWUiOiAxNzgzNDM3NTQwffRuAv-TrFgJe5u3DeCvpetqrVD5hocrDuR_JV4QWJvC5kAQLcVonRR_si0LFTYZhpbYMDMpRPW1FFwLMlQb4Q8",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_b6f98576639846a89cd3dc8c6c22c87f",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_episodes(
    request: Request,
    db: Session,
):

    query = db.query(models.Episodes)

    episodes_all = query.all()
    episodes_all = (
        [new_data.to_dict() for new_data in episodes_all]
        if episodes_all
        else episodes_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"episodes_all": episodes_all},
    }
    return res


async def get_episodes_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Episodes)
    query = query.filter(and_(models.Episodes.id == id))

    episodes_one = query.first()

    episodes_one = (
        (
            episodes_one.to_dict()
            if hasattr(episodes_one, "to_dict")
            else vars(episodes_one)
        )
        if episodes_one
        else episodes_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"episodes_one": episodes_one},
    }
    return res


async def post_episodes(
    request: Request,
    db: Session,
    raw_data: schemas.PostEpisodes,
):
    npc_id: Union[int, float] = raw_data.npc_id
    episode_title: str = raw_data.episode_title
    episode_content: str = raw_data.episode_content
    episode_order: Union[int, float] = raw_data.episode_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "npc_id": npc_id,
        "created_at_dt": created_at_dt,
        "episode_order": episode_order,
        "episode_title": episode_title,
        "updated_at_dt": updated_at_dt,
        "episode_content": episode_content,
    }
    new_episodes = models.Episodes(**record_to_be_added)
    db.add(new_episodes)
    db.commit()
    db.refresh(new_episodes)
    episodes_inserted_record = new_episodes.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"episodes_inserted_record": episodes_inserted_record},
    }
    return res


async def put_episodes_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEpisodesId,
):
    id: str = raw_data.id
    npc_id: Union[int, float] = raw_data.npc_id
    episode_title: str = raw_data.episode_title
    episode_content: str = raw_data.episode_content
    episode_order: Union[int, float] = raw_data.episode_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Episodes)
    query = query.filter(and_(models.Episodes.id == id))
    episodes_edited_record = query.first()

    if episodes_edited_record:
        for key, value in {
            "id": id,
            "npc_id": npc_id,
            "created_at_dt": created_at_dt,
            "episode_order": episode_order,
            "episode_title": episode_title,
            "updated_at_dt": updated_at_dt,
            "episode_content": episode_content,
        }.items():
            setattr(episodes_edited_record, key, value)

        db.commit()

        db.refresh(episodes_edited_record)

        episodes_edited_record = (
            episodes_edited_record.to_dict()
            if hasattr(episodes_edited_record, "to_dict")
            else vars(episodes_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"episodes_edited_record": episodes_edited_record},
    }
    return res


async def delete_episodes_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Episodes)
    query = query.filter(and_(models.Episodes.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        episodes_deleted = record_to_delete.to_dict()
    else:
        episodes_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"episodes_deleted": episodes_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """qs7hhK5uHH2C0hl3vYzvVSzFDPNlCq_qieXpuRCqz7Q="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def get_user_episode_progress(
    request: Request,
    db: Session,
):

    query = db.query(models.UserEpisodeProgress)

    user_episode_progress_all = query.all()
    user_episode_progress_all = (
        [new_data.to_dict() for new_data in user_episode_progress_all]
        if user_episode_progress_all
        else user_episode_progress_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_episode_progress_all": user_episode_progress_all},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    profile_name: str = raw_data.profile_name
    chosen_zodiac: str = raw_data.chosen_zodiac
    selected_traits: str = raw_data.selected_traits
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "profile_name": profile_name,
        "chosen_zodiac": chosen_zodiac,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "selected_traits": selected_traits,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def get_user_episode_progress_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserEpisodeProgress)
    query = query.filter(and_(models.UserEpisodeProgress.id == id))

    user_episode_progress_one = query.first()

    user_episode_progress_one = (
        (
            user_episode_progress_one.to_dict()
            if hasattr(user_episode_progress_one, "to_dict")
            else vars(user_episode_progress_one)
        )
        if user_episode_progress_one
        else user_episode_progress_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_episode_progress_one": user_episode_progress_one},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    profile_name: str = raw_data.profile_name
    chosen_zodiac: str = raw_data.chosen_zodiac
    selected_traits: str = raw_data.selected_traits
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "profile_name": profile_name,
            "chosen_zodiac": chosen_zodiac,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "selected_traits": selected_traits,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def put_npcs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNpcsId,
):
    id: str = raw_data.id
    npc_name: str = raw_data.npc_name
    portrait_url: str = raw_data.portrait_url
    backstory: str = raw_data.backstory
    required_traits: str = raw_data.required_traits
    compatibility_score: Union[int, float] = raw_data.compatibility_score
    match_status: str = raw_data.match_status
    queue_order: Union[int, float] = raw_data.queue_order
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Npcs)
    query = query.filter(and_(models.Npcs.id == id))
    npcs_edited_record = query.first()

    if npcs_edited_record:
        for key, value in {
            "id": id,
            "npc_name": npc_name,
            "backstory": backstory,
            "queue_order": queue_order,
            "match_status": match_status,
            "portrait_url": portrait_url,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "required_traits": required_traits,
            "compatibility_score": compatibility_score,
        }.items():
            setattr(npcs_edited_record, key, value)

        db.commit()

        db.refresh(npcs_edited_record)

        npcs_edited_record = (
            npcs_edited_record.to_dict()
            if hasattr(npcs_edited_record, "to_dict")
            else vars(npcs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"npcs_edited_record": npcs_edited_record},
    }
    return res


async def delete_npcs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Npcs)
    query = query.filter(and_(models.Npcs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        npcs_deleted = record_to_delete.to_dict()
    else:
        npcs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"npcs_deleted": npcs_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_user_episode_progress(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserEpisodeProgress,
):
    user_id: Union[int, float] = raw_data.user_id
    episode_id: Union[int, float] = raw_data.episode_id
    completion_status: str = raw_data.completion_status
    choices_made: str = raw_data.choices_made
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "episode_id": episode_id,
        "choices_made": choices_made,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "completion_status": completion_status,
    }
    new_user_episode_progress = models.UserEpisodeProgress(**record_to_be_added)
    db.add(new_user_episode_progress)
    db.commit()
    db.refresh(new_user_episode_progress)
    user_episode_progress_inserted_record = new_user_episode_progress.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "user_episode_progress_inserted_record": user_episode_progress_inserted_record
        },
    }
    return res


async def put_user_episode_progress_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserEpisodeProgressId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    episode_id: Union[int, float] = raw_data.episode_id
    completion_status: str = raw_data.completion_status
    choices_made: str = raw_data.choices_made
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserEpisodeProgress)
    query = query.filter(and_(models.UserEpisodeProgress.id == id))
    user_episode_progress_edited_record = query.first()

    if user_episode_progress_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "episode_id": episode_id,
            "choices_made": choices_made,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "completion_status": completion_status,
        }.items():
            setattr(user_episode_progress_edited_record, key, value)

        db.commit()

        db.refresh(user_episode_progress_edited_record)

        user_episode_progress_edited_record = (
            user_episode_progress_edited_record.to_dict()
            if hasattr(user_episode_progress_edited_record, "to_dict")
            else vars(user_episode_progress_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "user_episode_progress_edited_record": user_episode_progress_edited_record
        },
    }
    return res


async def delete_user_episode_progress_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserEpisodeProgress)
    query = query.filter(and_(models.UserEpisodeProgress.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_episode_progress_deleted = record_to_delete.to_dict()
    else:
        user_episode_progress_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_episode_progress_deleted": user_episode_progress_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """qs7hhK5uHH2C0hl3vYzvVSzFDPNlCq_qieXpuRCqz7Q="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """qs7hhK5uHH2C0hl3vYzvVSzFDPNlCq_qieXpuRCqz7Q=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
