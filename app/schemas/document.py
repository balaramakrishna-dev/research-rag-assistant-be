from pydantic import BaseModel


class UploadAccepted(BaseModel):
    file_name: str
    status: str = "processing"