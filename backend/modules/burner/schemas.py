from typing import List, Literal, Optional
from pydantic import BaseModel, Field

class RipRequest(BaseModel):
    device: str = Field(..., description="Путь к устройству, например /dev/sr0")
    filename: str = Field(..., min_length=1, description="Имя итогового ISO-файла в data/files/")

class BurnRequest(BaseModel):
    device: str = Field(..., description="Путь к устройству, например /dev/sr0")
    filename: str = Field(..., description="Имя ISO-файла из data/files/ или относительный путь data/")
    speed: Optional[int] = Field(None, ge=1, le=52, description="Скорость записи (None = авто)")
    eject_after: bool = Field(True, description="Открыть лоток после завершения записи")

class EraseRequest(BaseModel):
    device: str = Field(..., description="Путь к устройству, например /dev/sr0")
    mode: Literal["fast", "full"] = Field("fast", description="Режим очистки: fast или full")
    eject_after: bool = Field(False, description="Открыть лоток после очистки")

class CreateIsoFromFilesRequest(BaseModel):
    iso_name: str = Field(..., min_length=1, description="Имя создаваемого ISO-файла")
    volume_label: str = Field("ROM_ARCHIVE", max_length=32, description="Метка тома диска")
    source_dir: Optional[str] = Field(None, description="Относительный путь к папке внутри data/")

class CreateIsoFromSelectionRequest(BaseModel):
    items: List[str] = Field(..., min_length=1, description="Список относительных путей внутри data/")
    iso_name: str = Field(..., min_length=1, description="Имя создаваемого ISO-файла")
    volume_label: str = Field("ROM_SELECTION", max_length=32, description="Метка тома диска")

class ArchiveRequest(BaseModel):
    source_path: str = Field(..., description="Относительный путь внутри data/ (files/... или mounts/...)")
    archive_name: str = Field(..., min_length=1, description="Имя создаваемого архива")
    archive_format: Literal["7z", "zip"] = Field("7z", description="Формат архива: 7z или zip")
    compression_level: int = Field(5, ge=0, le=9, description="Уровень сжатия от 0 (без сжатия) до 9")
    split_size_mb: Optional[int] = Field(None, ge=1, le=100000, description="Размер тома в МБ (None = не разбивать)")
    pack_volumes_to_iso: bool = Field(False, description="Упаковать каждый созданный том в отдельный ISO в data/files/")

class ExtractRequest(BaseModel):
    source_path: str = Field(..., description="Относительный путь к архиву внутри data/")
    target_folder: Optional[str] = Field(None, description="Имя папки для распаковки рядом с архивом")

class ChecksumRequest(BaseModel):
    target_type: Literal["file", "device"] = Field(..., description="Тип объекта: file или device")
    target: str = Field(..., min_length=1, description="Относительный путь файла в data/ или устройство /dev/sr*")
    expected_hash: Optional[str] = Field(None, description="Эталонный SHA256 или MD5 для сверки")

class MergeVolumesRequest(BaseModel):
    paths: List[str] = Field(..., min_length=2)
    output_name: str = Field(..., min_length=1, max_length=255)
    extract_after: bool = False

RipDiscRequest = RipRequest
BurnIsoRequest = BurnRequest
EraseDiscRequest = EraseRequest
