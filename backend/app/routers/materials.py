
import uuid
import zipfile

from io import BytesIO
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    status,
    Query
)

from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Course, Material, Enrollment
from app.security import require_role, get_current_user


router = APIRouter(
    prefix="/materials",
    tags=["Learning Materials"]
)


# --------------------------------------------------
# 1. STORAGE CONFIGURATION
# --------------------------------------------------

UPLOAD_DIR = (
    Path(__file__).resolve().parents[2]
    / "uploads"
    / "materials"
)

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".ppt",
    ".pptx",
    ".doc",
    ".docx",
    ".txt"
}

MAX_FILE_SIZE = 10 * 1024 * 1024

# ZIP security limits
MAX_ZIP_FILES = 500
MAX_ZIP_TOTAL_SIZE = 50 * 1024 * 1024
MAX_ZIP_SINGLE_FILE_SIZE = 20 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100


# --------------------------------------------------
# 2. FILE CONTENT VALIDATION
# --------------------------------------------------

def validate_file_content(content: bytes, extension: str):

    if extension == ".pdf":

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file content"
            )

    elif extension in [".doc", ".ppt"]:

        office_signature = bytes.fromhex(
            "D0CF11E0A1B11AE1"
        )

        if not content.startswith(office_signature):
            raise HTTPException(
                status_code=400,
                detail="Invalid Microsoft Office file content"
            )

    elif extension in [".docx", ".pptx"]:

        try:

            with zipfile.ZipFile(BytesIO(content)) as archive:

                files = archive.infolist()

                # Check number of files
                if len(files) > MAX_ZIP_FILES:
                    raise HTTPException(
                        status_code=400,
                        detail="Office document contains too many files"
                    )

                filenames = {
                    item.filename for item in files
                }

                # Required Office document structure
                required_files = {
                    "[Content_Types].xml",
                    "_rels/.rels"
                }

                if extension == ".docx":
                    required_files.add("word/document.xml")

                else:
                    required_files.add("ppt/presentation.xml")

                if not required_files.issubset(filenames):
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid Office document structure"
                    )

                total_uncompressed_size = 0

                for item in files:

                    # Reject encrypted files
                    if item.flag_bits & 0x1:
                        raise HTTPException(
                            status_code=400,
                            detail="Encrypted Office files are not allowed"
                        )

                    # Reject unsupported compression
                    if item.compress_type not in (
                        zipfile.ZIP_STORED,
                        zipfile.ZIP_DEFLATED
                    ):
                        raise HTTPException(
                            status_code=400,
                            detail="Unsupported ZIP compression method"
                        )

                    # Reject oversized individual files
                    if item.file_size > MAX_ZIP_SINGLE_FILE_SIZE:
                        raise HTTPException(
                            status_code=400,
                            detail="Office document contains an oversized file"
                        )

                    total_uncompressed_size += item.file_size

                    # Reject excessive total uncompressed size
                    if total_uncompressed_size > MAX_ZIP_TOTAL_SIZE:
                        raise HTTPException(
                            status_code=400,
                            detail="Office document exceeds allowed uncompressed size"
                        )

                    # Check compression ratio
                    if item.file_size > 0:

                        if item.compress_size == 0:
                            raise HTTPException(
                                status_code=400,
                                detail="Suspicious ZIP compression detected"
                            )

                        compression_ratio = (
                            item.file_size / item.compress_size
                        )

                        if compression_ratio > MAX_COMPRESSION_RATIO:
                            raise HTTPException(
                                status_code=400,
                                detail="Suspicious ZIP compression ratio detected"
                            )

        except HTTPException:
            raise

        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=400,
                detail="Invalid Office document file"
            )

        except (OSError, RuntimeError, ValueError):
            raise HTTPException(
                status_code=400,
                detail="Unable to validate Office document"
            )

    elif extension == ".txt":

        if b"\x00" in content:
            raise HTTPException(
                status_code=400,
                detail="Invalid text file content"
            )

        try:
            content.decode("utf-8")

        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400,
                detail="Text file must use UTF-8 encoding"
            )


# --------------------------------------------------
# 3. SEARCH AND FILTER HELPER
# --------------------------------------------------

def filter_materials(query, search, file_type):

    if search and search.strip():

        query = query.filter(
            Material.title.ilike(
                f"%{search.strip()}%"
            )
        )

    if file_type:

        normalized_type = (
            file_type.strip().lower().lstrip(".")
        )

        query = query.filter(
            Material.material_type.ilike(normalized_type)
        )

    return query


# --------------------------------------------------
# 4. FORMAT MATERIAL RESPONSE
# --------------------------------------------------

def format_material(material):

    return {
        "id": material.id,
        "course_id": material.course_id,
        "title": material.title,
        "file_url": f"/materials/{material.id}/download",
        "material_type": material.material_type,
        "uploaded_by_id": material.uploaded_by_id,
        "uploaded_at": material.uploaded_at
    }


# --------------------------------------------------
# 5. CHECK COURSE ACCESS
# --------------------------------------------------

def check_course_access(course, current_user, db):

    if current_user.role == "admin":
        return

    if current_user.role == "instructor":

        if course.instructor_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can access only your own courses"
            )

        return

    if current_user.role == "student":

        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course.id
        ).first()

        if not enrollment:
            raise HTTPException(
                status_code=403,
                detail="You are not enrolled in this course"
            )

        return

    raise HTTPException(
        status_code=403,
        detail="Access denied"
    )


# --------------------------------------------------
# 6. UPLOAD LEARNING MATERIAL
# --------------------------------------------------

@router.post(
    "/course/{course_id}",
    status_code=status.HTTP_201_CREATED
)
def upload_material(
    course_id: int,
    title: str = Form(..., min_length=2, max_length=150),
    file: UploadFile = File(...),
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):

    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can upload materials only to your own courses"
        )

    clean_title = title.strip()

    if len(clean_title) < 2:
        raise HTTPException(
            status_code=400,
            detail="Material title must contain at least 2 characters"
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format"
        )

    file_path = None

    try:

        content = file.file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size must not exceed 10 MB"
            )

        validate_file_content(content, extension)

        unique_filename = (
            f"{uuid.uuid4().hex}{extension}"
        )

        file_path = UPLOAD_DIR / unique_filename

        with open(file_path, "xb") as uploaded_file:
            uploaded_file.write(content)

        material = Material(
            course_id=course_id,
            uploaded_by_id=current_user.id,
            title=clean_title,
            file_url=unique_filename,
            material_type=extension.lstrip(".")
        )

        db.add(material)
        db.commit()
        db.refresh(material)

        return {
            "message": "Learning material uploaded successfully",
            "material": format_material(material)
        }

    except HTTPException:
        db.rollback()

        if file_path and file_path.exists():
            file_path.unlink()

        raise

    except Exception:
        db.rollback()

        if file_path and file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Unable to upload learning material"
        )

    finally:
        file.file.close()


# --------------------------------------------------
# 7. GET COURSE MATERIALS WITH SEARCH AND FILTER
# --------------------------------------------------

@router.get("/course/{course_id}")
def get_course_materials(
    course_id: int,
    search: str = Query(None, max_length=100),
    file_type: str = Query(None, max_length=10),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    check_course_access(course, current_user, db)

    query = db.query(Material).filter(
        Material.course_id == course_id
    )

    query = filter_materials(
        query,
        search,
        file_type
    )

    materials = query.order_by(
        Material.uploaded_at.desc()
    ).all()

    return [
        format_material(material)
        for material in materials
    ]


# --------------------------------------------------
# 8. GET INSTRUCTOR MATERIALS WITH SEARCH AND FILTER
# --------------------------------------------------

@router.get("/my-materials")
def get_my_materials(
    search: str = Query(None, max_length=100),
    file_type: str = Query(None, max_length=10),
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):

    query = db.query(Material).filter(
        Material.uploaded_by_id == current_user.id
    )

    query = filter_materials(
        query,
        search,
        file_type
    )

    materials = query.order_by(
        Material.uploaded_at.desc()
    ).all()

    return [
        format_material(material)
        for material in materials
    ]


# --------------------------------------------------
# 9. DOWNLOAD LEARNING MATERIAL
# --------------------------------------------------

@router.get("/{material_id}/download")
def download_material(
    material_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    material = db.query(Material).filter(
        Material.id == material_id
    ).first()

    if not material:
        raise HTTPException(
            status_code=404,
            detail="Material not found"
        )

    course = db.query(Course).filter(
        Course.id == material.course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    check_course_access(
        course,
        current_user,
        db
    )

    stored_filename = material.file_url

    if (
        not stored_filename
        or Path(stored_filename).name != stored_filename
    ):
        raise HTTPException(
            status_code=404,
            detail="Invalid file reference"
        )

    file_path = UPLOAD_DIR / stored_filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found on server"
        )

    return FileResponse(
        path=file_path,
        filename=f"{material.title}{file_path.suffix}",
        media_type="application/octet-stream"
    )


# --------------------------------------------------
# 10. DELETE LEARNING MATERIAL
# --------------------------------------------------

@router.delete("/{material_id}")
def delete_material(
    material_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    material = db.query(Material).filter(
        Material.id == material_id
    ).first()

    if not material:
        raise HTTPException(
            status_code=404,
            detail="Material not found"
        )

    if current_user.role == "instructor":

        if material.uploaded_by_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can delete only your own materials"
            )

    elif current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    stored_filename = material.file_url

    if (
        not stored_filename
        or Path(stored_filename).name != stored_filename
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid file reference"
        )

    file_path = UPLOAD_DIR / stored_filename

    try:

        db.delete(material)
        db.commit()

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete learning material"
        )

    try:

        if file_path.is_file():
            file_path.unlink()

    except OSError:

        raise HTTPException(
            status_code=500,
            detail=(
                "Material record deleted, but physical file "
                "could not be removed"
            )
        )

    return {
        "message": "Learning material deleted successfully",
        "material_id": material_id
    }
