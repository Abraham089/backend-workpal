from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import Session
from starlette import status
from typing import Annotated, List
from .models import InstitutionResponse, InstitutionCreate, InstitutionUpdate
from ..institution_with_user.models import InstitutionWithUserCreate, InstitutionalRole, UserInstitutionMembershipResponse, InstitutionMemberResponse
from ..users.models import UserResponse
from ..users.service import UserService
from .service import InstitutionService
from ..institution_with_user.service import InstitutionWithUserService
from ..auth.service import get_admin_user, get_updatable_institution_user, get_institutional_user
from backend_workpal.database.database import get_session

router = APIRouter(
  prefix="/institutions",
  tags=["institutions"],
  responses= {404: {"description": "not found"}}
)

institution_service = InstitutionService()

user_service = UserService()

institution_with_user_service = InstitutionWithUserService()

@router.get("/", response_model=List[InstitutionResponse], status_code=status.HTTP_200_OK)
def read_institutions(
  current_user: Annotated[UserResponse, Depends(get_admin_user)],
  session: Annotated[Session, Depends(get_session)],
):
  
  institutions = institution_service.get_all_institutions(session)

  return institutions

@router.get("/{institution_id}/", response_model=InstitutionResponse, status_code=status.HTTP_200_OK)
def read_institution_by_id(
  current_user: Annotated[UserResponse, Depends(get_institutional_user)],
  institution_id: int,
  session: Annotated[Session, Depends(get_session)],
):
  
  institution = institution_service.get_institution_by_id(institution_id, session)

  if not institution:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail=f"No se encontro la institucion con id {institution_id}"
      )
  
  return institution

@router.get("/{institution_id}/institutional_members/", response_model=List[InstitutionMemberResponse], status_code=status.HTTP_200_OK)
def read_all_members_in_institution(
  current_user: Annotated[UserInstitutionMembershipResponse | UserResponse, Depends(get_institutional_user)],
  institution_id: int,
  session: Annotated[Session, Depends(get_session)],
):
  institutional_users = institution_service.get_all_members_in_institution(institution_id, session)
  
  return institutional_users

@router.get("/{institution_id}/institutional_member/{user_id}/", response_model=InstitutionMemberResponse, status_code=status.HTTP_200_OK)
def read_certain_institutional_member(
  current_user: Annotated[UserInstitutionMembershipResponse | UserResponse, Depends(get_updatable_institution_user)],
  institution_id: int,
  user_id: int,
  session: Annotated[Session, Depends(get_session)],
):
  _, user, institutional_user = institution_service.get_certain_institutional_member(user_id, institution_id, session)

  if not user:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail="No se encontro el usuario institucional")

  if not institutional_user:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail="No se encontro el usuario institucional")

  institutional_user.user = user
  
  return institutional_user

@router.post("/", response_model=InstitutionResponse, status_code=status.HTTP_201_CREATED)
def post_new_institution(
  current_user: Annotated[UserResponse, Depends(get_admin_user)],
  institution_data: InstitutionCreate,
  session: Annotated[Session, Depends(get_session)],
):
  admin_user = user_service.read_user_by_id(institution_data.admin_user_id, session)

  if not admin_user:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail=f"No se encontro un usuario con id {institution_data.admin_user_id}")
  
  new_institution = institution_service.create_institution(institution_data, session=session)

  if not new_institution:
    raise HTTPException(
      status_code=status.HTTP_409_CONFLICT,
      detail="Ya existe una institucion con esta informacion"
      )
  
  return new_institution

@router.post("/{institution_id}/institutional_member/", response_model=UserInstitutionMembershipResponse, status_code=status.HTTP_201_CREATED)
def post_institutional_user(
  current_user: Annotated[UserInstitutionMembershipResponse | UserResponse, Depends(get_updatable_institution_user)],
  institution_id: int,
  new_institutional_user_data: InstitutionWithUserCreate,
  session: Annotated[Session, Depends(get_session)],
):
  existing_user = user_service.read_user_by_id(new_institutional_user_data.user_id, session)

  if not existing_user:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail=f"No se encontro un usuario con id {new_institutional_user_data.user_id}")

  existing_institution = institution_service.get_institution_by_id(institution_id, session)

  if not existing_institution:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail=f"No se encontro una institucion con id {institution_id}")
  
  new_institutional_user = institution_with_user_service.create_new_institutional_user(institution_id, new_institutional_user_data, session)
  
  if not new_institutional_user:
    raise HTTPException(
      status_code=status.HTTP_409_CONFLICT,
      detail=f"Ya se encuentra el usuario dentro de la institucion con id {institution_id}"
      )
  
  return new_institutional_user

@router.put("/{institution_id}/", response_model=InstitutionResponse, status_code=status.HTTP_200_OK)
def update_institution(
  current_user: Annotated[UserInstitutionMembershipResponse | UserResponse, Depends(get_updatable_institution_user)],
  institution_id: int,
  institution_data: InstitutionUpdate,
  session: Annotated[Session, Depends(get_session)],
):
  updated_insitution = institution_service.update_institution(institution_id, institution_data, session)

  if not updated_insitution:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail="No fue posible editar la institucion"
      )
  
  return updated_insitution

@router.delete("/{institution_id}/", response_model=int, status_code=status.HTTP_200_OK)
def delete_institution(
  current_user: Annotated[UserResponse, Depends(get_admin_user)],
  institution_id: int,
  session: Annotated[Session, Depends(get_session)],
):
  deleted_institution = institution_service.delete_institution(institution_id, session)

  if not deleted_institution:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=f"No fue posible eliminar la institucion con id {institution_id}")
  
  return deleted_institution
