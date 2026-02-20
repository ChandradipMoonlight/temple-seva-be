"""Configurable storage service for files (Local/S3/Supabase)"""
import os
from pathlib import Path
from typing import BinaryIO, Optional

import boto3
from botocore.exceptions import ClientError

from app.config import get_settings

settings = get_settings()


class StorageService:
    """Storage service with configurable backends"""

    def __init__(self):
        self.storage_type = settings.STORAGE_TYPE
        if self.storage_type == "s3":
            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
            self.bucket_name = settings.AWS_S3_BUCKET
        elif self.storage_type == "local":
            self.local_path = Path(settings.STORAGE_LOCAL_PATH)
            self.local_path.mkdir(parents=True, exist_ok=True)

    async def upload_file(
        self, file_content: bytes, file_path: str, content_type: Optional[str] = None
    ) -> str:
        """Upload file and return URL"""
        if self.storage_type == "local":
            return await self._upload_local(file_content, file_path)
        elif self.storage_type == "s3":
            return await self._upload_s3(file_content, file_path, content_type)
        elif self.storage_type == "supabase":
            return await self._upload_supabase(file_content, file_path, content_type)
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")

    async def _upload_local(self, file_content: bytes, file_path: str) -> str:
        """Upload to local filesystem"""
        full_path = self.local_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(file_content)
        return f"/uploads/{file_path}"

    async def _upload_s3(self, file_content: bytes, file_path: str, content_type: Optional[str]) -> str:
        """Upload to S3"""
        try:
            extra_args = {}
            if content_type:
                extra_args["ContentType"] = content_type
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_path,
                Body=file_content,
                **extra_args,
            )
            return f"https://{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/{file_path}"
        except ClientError as e:
            raise Exception(f"Failed to upload to S3: {str(e)}")

    async def _upload_supabase(self, file_content: bytes, file_path: str, content_type: Optional[str]) -> str:
        """Upload to Supabase Storage"""
        # TODO: Implement Supabase storage upload
        # from supabase import create_client
        # supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        # response = supabase.storage.from_("receipts").upload(file_path, file_content, file_options={"content-type": content_type})
        # return supabase.storage.from_("receipts").get_public_url(file_path)
        raise NotImplementedError("Supabase storage not yet implemented")

    async def download_file(self, file_path: str) -> bytes:
        """Download file content"""
        if self.storage_type == "local":
            return await self._download_local(file_path)
        elif self.storage_type == "s3":
            return await self._download_s3(file_path)
        elif self.storage_type == "supabase":
            return await self._download_supabase(file_path)
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")

    async def _download_local(self, file_path: str) -> bytes:
        """Download from local filesystem"""
        full_path = self.local_path / file_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        return full_path.read_bytes()

    async def _download_s3(self, file_path: str) -> bytes:
        """Download from S3"""
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=file_path)
            return response["Body"].read()
        except ClientError as e:
            raise Exception(f"Failed to download from S3: {str(e)}")

    async def _download_supabase(self, file_path: str) -> bytes:
        """Download from Supabase Storage"""
        # TODO: Implement Supabase storage download
        raise NotImplementedError("Supabase storage not yet implemented")

    async def delete_file(self, file_path: str) -> bool:
        """Delete file"""
        if self.storage_type == "local":
            return await self._delete_local(file_path)
        elif self.storage_type == "s3":
            return await self._delete_s3(file_path)
        elif self.storage_type == "supabase":
            return await self._delete_supabase(file_path)
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")

    async def _delete_local(self, file_path: str) -> bool:
        """Delete from local filesystem"""
        full_path = self.local_path / file_path
        if full_path.exists():
            full_path.unlink()
            return True
        return False

    async def _delete_s3(self, file_path: str) -> bool:
        """Delete from S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=file_path)
            return True
        except ClientError:
            return False

    async def _delete_supabase(self, file_path: str) -> bool:
        """Delete from Supabase Storage"""
        # TODO: Implement Supabase storage delete
        raise NotImplementedError("Supabase storage not yet implemented")


# Global instance
storage_service = StorageService()
