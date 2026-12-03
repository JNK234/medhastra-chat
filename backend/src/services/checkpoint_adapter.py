# ABOUTME: Supabase checkpoint adapter for LangGraph persistent state storage
# ABOUTME: Replaces MemorySaver with production-ready database checkpointing for medical training sessions

from __future__ import annotations

import json
import json as json_module
import logging
from collections.abc import Iterator
from typing import Any

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    Checkpoint,
    CheckpointMetadata,
)

from ..database.connection import (
    AuthenticatedUser,
    get_authenticated_db,
)

logger = logging.getLogger(__name__)


class SupabaseCheckpointAdapter(BaseCheckpointSaver):
    """
    Production-ready checkpoint adapter for LangGraph using Supabase

    Stores LangGraph state in Supabase with proper RLS and encryption
    for medical training session persistence and recovery
    """

    def __init__(self, user: AuthenticatedUser | None = None):
        super().__init__()
        self.user = user
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    def set_user_context(self, user: AuthenticatedUser) -> None:
        """Set authenticated user context for RLS"""
        self.user = user

    async def aget(
        self, config: RunnableConfig, *, before: RunnableConfig | None = None
    ) -> Checkpoint | None:
        """
        Retrieve checkpoint asynchronously with Supabase RLS

        Args:
            config: Runnable configuration with thread_id
            before: Optional checkpoint to retrieve state before

        Returns:
            Checkpoint if found, None otherwise
        """
        if not self.user:
            raise ValueError(
                "User context required for authenticated checkpoint access"
            )

        try:
            thread_id = config.get("configurable", {}).get("thread_id")
            if not thread_id:
                return None

            async with get_authenticated_db(self.user.session_token) as (
                auth_user,
                conn,
            ):
                # Query with before parameter for time-travel debugging
                query = """
                    SELECT
                        id, thread_id, checkpoint_data, metadata, created_at,
                        parent_checkpoint_id, checkpoint_ns
                    FROM agent_checkpoints
                    WHERE thread_id = $1
                        AND institution_id = $2
                """
                params = [thread_id, self.user.institution_id]

                if before:
                    before_config = before.get("configurable", {})
                    if checkpoint_id := before_config.get("checkpoint_id"):
                        query += " AND created_at < (SELECT created_at FROM agent_checkpoints WHERE id = $3)"
                        params.append(checkpoint_id)

                query += " ORDER BY created_at DESC LIMIT 1"

                row = await conn.fetchrow(query, *params)

                if not row:
                    return None

                # Deserialize checkpoint data
                checkpoint_data = json_module.loads(row["checkpoint_data"])
                json.loads(row["metadata"]) if row["metadata"] else {}

                checkpoint = Checkpoint(
                    v=1,  # Checkpoint version
                    id=str(row["id"]),
                    ts=row["created_at"].timestamp(),
                    channel_values=checkpoint_data.get("channel_values", {}),
                    channel_versions=checkpoint_data.get("channel_versions", {}),
                    versions_seen=checkpoint_data.get("versions_seen", {}),
                    pending_sends=checkpoint_data.get("pending_sends", []),
                )

                # Update config with checkpoint ID
                config = {
                    **config,
                    "configurable": {
                        **config.get("configurable", {}),
                        "checkpoint_id": str(row["id"]),
                        "checkpoint_ns": row["checkpoint_ns"] or "",
                    },
                }

                self.logger.debug(
                    f"Retrieved checkpoint {row['id']} for thread {thread_id}"
                )
                return checkpoint

        except Exception as e:
            self.logger.error(f"Failed to retrieve checkpoint: {str(e)}")
            return None

    def get(
        self, config: RunnableConfig, *, before: RunnableConfig | None = None
    ) -> Checkpoint | None:
        """Synchronous checkpoint retrieval - not implemented for async-only service"""
        raise NotImplementedError(
            "Synchronous checkpoint retrieval not supported. Use aget() for async retrieval."
        )

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: dict[str, int],
    ) -> RunnableConfig:
        """
        Store checkpoint asynchronously with Supabase persistence

        Args:
            config: Runnable configuration with thread_id
            checkpoint: Checkpoint data to store
            metadata: Checkpoint metadata
            new_versions: New channel versions

        Returns:
            Updated config with checkpoint_id
        """
        if not self.user:
            raise ValueError(
                "User context required for authenticated checkpoint storage"
            )

        try:
            thread_id = config.get("configurable", {}).get("thread_id")
            if not thread_id:
                raise ValueError("thread_id required in config.configurable")

            # Extract session_id from thread_id
            session_id = (
                thread_id.replace("session_", "")
                if thread_id.startswith("session_")
                else None
            )

            # Serialize checkpoint data
            checkpoint_data = {
                "channel_values": checkpoint.channel_values,
                "channel_versions": checkpoint.channel_versions,
                "versions_seen": checkpoint.versions_seen,
                "pending_sends": checkpoint.pending_sends,
            }

            serialized_data = json_module.dumps(checkpoint_data, default=str)
            metadata_json = json.dumps(metadata or {})

            # Get parent checkpoint ID if exists
            parent_checkpoint_id = config.get("configurable", {}).get("checkpoint_id")
            checkpoint_ns = config.get("configurable", {}).get("checkpoint_ns", "")

            async with get_authenticated_db(self.user.session_token) as (
                auth_user,
                conn,
            ):
                # Insert checkpoint with RLS protection
                result = await conn.fetchrow(
                    """
                    INSERT INTO agent_checkpoints (
                        thread_id, session_id, institution_id, checkpoint_data,
                        metadata, parent_checkpoint_id, checkpoint_ns, created_by
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    RETURNING id, created_at
                    """,
                    thread_id,
                    session_id,
                    self.user.institution_id,
                    serialized_data,
                    metadata_json,
                    parent_checkpoint_id,
                    checkpoint_ns,
                    self.user.user_id,
                )

                checkpoint_id = str(result["id"])

                # Clean up old checkpoints (keep last 10 per thread)
                await conn.execute(
                    """
                    DELETE FROM agent_checkpoints
                    WHERE thread_id = $1
                        AND institution_id = $2
                        AND id NOT IN (
                            SELECT id FROM agent_checkpoints
                            WHERE thread_id = $1 AND institution_id = $2
                            ORDER BY created_at DESC
                            LIMIT 10
                        )
                    """,
                    thread_id,
                    self.user.institution_id,
                )

                self.logger.debug(
                    f"Stored checkpoint {checkpoint_id} for thread {thread_id}"
                )

                # Return updated config
                return {
                    **config,
                    "configurable": {
                        **config.get("configurable", {}),
                        "checkpoint_id": checkpoint_id,
                        "checkpoint_ts": result["created_at"].timestamp(),
                    },
                }

        except Exception as e:
            self.logger.error(f"Failed to store checkpoint: {str(e)}")
            raise

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: dict[str, int],
    ) -> RunnableConfig:
        """Synchronous checkpoint storage - not implemented for async-only service"""
        raise NotImplementedError(
            "Synchronous checkpoint storage not supported. Use aput() for async storage."
        )

    async def alist(
        self,
        config: RunnableConfig,
        *,
        filter: dict[str, Any] | None = None,
        before: RunnableConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[tuple[RunnableConfig, Checkpoint, CheckpointMetadata]]:
        """
        List checkpoints asynchronously with optional filtering

        Args:
            config: Runnable configuration with thread_id
            filter: Optional metadata filters
            before: Optional checkpoint to list before
            limit: Maximum number of checkpoints to return

        Yields:
            Tuples of (config, checkpoint, metadata)
        """
        if not self.user:
            raise ValueError(
                "User context required for authenticated checkpoint access"
            )

        try:
            thread_id = config.get("configurable", {}).get("thread_id")
            if not thread_id:
                return

            async with get_authenticated_db(self.user.session_token) as (
                auth_user,
                conn,
            ):
                query = """
                    SELECT
                        id, thread_id, checkpoint_data, metadata, created_at,
                        parent_checkpoint_id, checkpoint_ns
                    FROM agent_checkpoints
                    WHERE thread_id = $1
                        AND institution_id = $2
                """
                params = [thread_id, self.user.institution_id]

                # Add before filter
                if before:
                    before_config = before.get("configurable", {})
                    if checkpoint_id := before_config.get("checkpoint_id"):
                        query += " AND created_at < (SELECT created_at FROM agent_checkpoints WHERE id = $3)"
                        params.append(checkpoint_id)

                # Add metadata filters
                if filter:
                    for key, value in filter.items():
                        query += f" AND metadata->>${len(params)} = ${len(params) + 1}"
                        params.extend([key, json.dumps(value)])

                query += " ORDER BY created_at DESC"

                if limit:
                    query += f" LIMIT ${len(params) + 1}"
                    params.append(limit)

                rows = await conn.fetch(query, *params)

                for row in rows:
                    # Deserialize checkpoint
                    checkpoint_data = json_module.loads(row["checkpoint_data"])
                    metadata = json.loads(row["metadata"]) if row["metadata"] else {}

                    checkpoint = Checkpoint(
                        v=1,
                        id=str(row["id"]),
                        ts=row["created_at"].timestamp(),
                        channel_values=checkpoint_data.get("channel_values", {}),
                        channel_versions=checkpoint_data.get("channel_versions", {}),
                        versions_seen=checkpoint_data.get("versions_seen", {}),
                        pending_sends=checkpoint_data.get("pending_sends", []),
                    )

                    # Create config for this checkpoint
                    checkpoint_config = {
                        **config,
                        "configurable": {
                            **config.get("configurable", {}),
                            "checkpoint_id": str(row["id"]),
                            "checkpoint_ns": row["checkpoint_ns"] or "",
                        },
                    }

                    yield checkpoint_config, checkpoint, CheckpointMetadata(**metadata)

        except Exception as e:
            self.logger.error(f"Failed to list checkpoints: {str(e)}")
            return

    def list(
        self,
        config: RunnableConfig,
        *,
        filter: dict[str, Any] | None = None,
        before: RunnableConfig | None = None,
        limit: int | None = None,
    ) -> Iterator[tuple[RunnableConfig, Checkpoint, CheckpointMetadata]]:
        """Synchronous checkpoint listing - not implemented for async-only service"""
        raise NotImplementedError(
            "Synchronous checkpoint listing not supported. Use alist() for async listing."
        )

    async def get_thread_history(
        self,
        thread_id: str,
        limit: int = 50,
        include_metadata: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Get checkpoint history for medical training session analysis

        Args:
            thread_id: Thread identifier
            limit: Maximum checkpoints to return
            include_metadata: Whether to include metadata in response

        Returns:
            List of checkpoint history entries
        """
        if not self.user:
            raise ValueError("User context required for thread history access")

        try:
            async with get_authenticated_db(self.user.session_token) as (
                auth_user,
                conn,
            ):
                rows = await conn.fetch(
                    """
                    SELECT
                        id, created_at, metadata, checkpoint_ns,
                        CASE
                            WHEN $3 THEN checkpoint_data
                            ELSE NULL
                        END as checkpoint_data
                    FROM agent_checkpoints
                    WHERE thread_id = $1
                        AND institution_id = $2
                    ORDER BY created_at DESC
                    LIMIT $4
                    """,
                    thread_id,
                    self.user.institution_id,
                    include_metadata,
                    limit,
                )

                history = []
                for row in rows:
                    entry = {
                        "checkpoint_id": str(row["id"]),
                        "created_at": row["created_at"].isoformat(),
                        "checkpoint_ns": row["checkpoint_ns"],
                    }

                    if include_metadata and row["metadata"]:
                        entry["metadata"] = json.loads(row["metadata"])

                    if row["checkpoint_data"]:
                        # Include summary of checkpoint state
                        checkpoint_data = json_module.loads(row["checkpoint_data"])
                        entry["state_summary"] = {
                            "channel_count": len(
                                checkpoint_data.get("channel_values", {})
                            ),
                            "message_count": len(
                                checkpoint_data.get("channel_values", {}).get(
                                    "messages", []
                                )
                            ),
                            "pending_sends": len(
                                checkpoint_data.get("pending_sends", [])
                            ),
                        }

                    history.append(entry)

                return history

        except Exception as e:
            self.logger.error(f"Failed to get thread history: {str(e)}")
            return []

    async def cleanup_old_checkpoints(
        self, older_than_days: int = 30, dry_run: bool = True
    ) -> dict[str, int]:
        """
        Clean up old checkpoints for storage optimization

        Args:
            older_than_days: Delete checkpoints older than this many days
            dry_run: If True, only count checkpoints without deleting

        Returns:
            Statistics about cleanup operation
        """
        if not self.user or self.user.role != "admin":
            raise ValueError("Admin user context required for checkpoint cleanup")

        try:
            async with get_authenticated_db(self.user.session_token) as (
                auth_user,
                conn,
            ):
                # Count checkpoints to be deleted
                count_query = f"""
                    SELECT COUNT(*) as count
                    FROM agent_checkpoints
                    WHERE created_at < NOW() - INTERVAL '{older_than_days} days'
                        AND institution_id = $1
                """

                count_result = await conn.fetchrow(
                    count_query, self.user.institution_id
                )
                total_count = count_result["count"]

                if dry_run:
                    return {
                        "total_checkpoints": total_count,
                        "deleted": 0,
                        "dry_run": True,
                    }

                # Delete old checkpoints
                delete_result = await conn.execute(
                    f"""
                    DELETE FROM agent_checkpoints
                    WHERE created_at < NOW() - INTERVAL '{older_than_days} days'
                        AND institution_id = $1
                    """,
                    self.user.institution_id,
                )

                deleted_count = int(delete_result.split()[-1])

                self.logger.info(f"Cleaned up {deleted_count} old checkpoints")

                return {
                    "total_checkpoints": total_count,
                    "deleted": deleted_count,
                    "dry_run": False,
                }

        except Exception as e:
            self.logger.error(f"Failed to cleanup checkpoints: {str(e)}")
            return {"error": str(e), "total_checkpoints": 0, "deleted": 0}


class CheckpointFactory:
    """Factory for creating checkpoint adapters with user context"""

    @staticmethod
    def create_supabase_adapter(user: AuthenticatedUser) -> SupabaseCheckpointAdapter:
        """Create Supabase checkpoint adapter with user context"""
        return SupabaseCheckpointAdapter(user=user)

    @staticmethod
    def create_memory_adapter():
        """Create memory adapter for development/testing"""
        from langgraph.checkpoint.memory import MemorySaver

        return MemorySaver()
