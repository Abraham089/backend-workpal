from sqlmodel import Session
from fastapi.testclient import TestClient
from backend_workpal.api.v1.roles.models import Roles
from backend_workpal.api.v1.users.models import UserSummary, UserCreate
from backend_workpal.api.v1.institutions.models import InstitutionCreate, InstitutionResponse, InstitutionUpdate
from backend_workpal.database.database import save

def _create_and_login_user(
    client: TestClient,
    session: Session,
    rol: str = "admin",
    username: str = "example123",
    mail: str = "examplemail@gmail.com",
    password: str = "example_password123",
):
  rol = Roles(name=rol)
  saved_rol = save(session, rol)
      
  user = UserCreate(
    name="example name",
    last_name="example last name",
    username=username,
    mail=mail,
    is_active=True,
    password=password,
    role_id=saved_rol.id
  )
  
  user_response = client.post("/v1/users/", json=user.model_dump())
  user_data = UserSummary.model_validate(user_response.json())
  
  assert user_response.status_code == 201
  
  login_data = {
      "username": username,
      "password": password
    }
  
  login_response = client.post("/v1/auth/token", data=login_data)
  assert login_response.status_code == 202

  return user_data

def _create_institution(client: TestClient, session: Session, name: str, description: str, color: str, logo: str):
  new_institution = InstitutionCreate(
    name=name,
    description=description,
    color=color,
    logo=logo
  )

  new_institution_response = client.post("/v1/institutions/", json=new_institution.model_dump(mode="json"))
  assert new_institution_response.status_code == 201

  data = new_institution_response.json()
  new_institution = InstitutionResponse.model_validate(data)
  return new_institution

def test_post_institution(client: TestClient, session: Session):
  _create_and_login_user(client=client, session=session, rol="Admin")

  new_institution = _create_institution(
    client=client,
    session=session,
    name="Example institution",
    description="Example",
    color="fafafa",
    logo="Example logo"
  )

  assert new_institution.id == 1
  assert new_institution.name == "Example institution"
  assert new_institution.description == "Example"
  assert new_institution.color == "fafafa"
  assert new_institution.logo =="Example logo"
  assert new_institution.users == []

  _create_and_login_user(client=client, session=session, username="example1234", mail="examplemail2@gmail.com", rol="no admin")

  new_institution_response = client.post("/v1/institutions/", json=new_institution.model_dump(mode="json"))
  assert new_institution_response.status_code == 403

def test_read_institutions(client: TestClient, session: Session):
  _create_and_login_user(client=client, session=session, rol="Admin")

  _create_institution(
    client=client,
    session=session,
    name="Example institution",
    description="Example",
    color="fafafa",
    logo="Example logo"
  )

  _create_institution(
    client=client,
    session=session,
    name="Example institution 2",
    description="Example 2",
    color="fafafa",
    logo="Example logo 2"
  )

  institutions_response = client.get("/v1/institutions/")
  assert institutions_response.status_code == 200

  data = institutions_response.json()

  assert len(data) > 0

def test_read_institution_by_id(client: TestClient, session: Session):
  _create_and_login_user(client=client, session=session, rol="Admin")

  _create_institution(
    client=client,
    session=session,
    name="Example institution",
    description="Example",
    color="fafafa",
    logo="Example logo"
  )

  institution_response = client.get("/v1/institutions/999")
  assert institution_response.status_code == 404

  institution_response = client.get("/v1/institutions/1")
  assert institution_response.status_code == 200

  institution_data = InstitutionResponse.model_validate(institution_response.json())
  assert institution_data.id == 1
  assert institution_data.name == "Example institution"
  assert institution_data.description == "Example"
  assert institution_data.color == "fafafa"
  assert institution_data.logo == "Example logo"
  assert institution_data.users == []

def test_put_institution(client: TestClient, session: Session):
  _create_and_login_user(client=client, session=session)

  new_institution = _create_institution(
    client=client,
    session=session,
    name="Example institution",
    description="Example",
    color="fafafa",
    logo="Example logo"
  )

  update_institution_data = InstitutionUpdate(
    name="Another example",
    description="Another example",
    color="fsfsfs",
    logo="Another logo"
  )

  updated_institution_response = client.put("/v1/institutions/999", json=update_institution_data.model_dump(mode="json"))
  assert updated_institution_response.status_code == 400

  updated_institution_response = client.put("/v1/institutions/1", json=update_institution_data.model_dump(mode="json"))
  assert updated_institution_response.status_code == 200

  data = updated_institution_response.json()
  updated_institution = InstitutionResponse.model_validate(data)
  assert updated_institution.name == "Another example"
  assert updated_institution.description == "Another example"
  assert updated_institution.color == "fsfsfs"
  assert updated_institution.logo == "Another logo"

def test_delete_institution(client: TestClient, session: Session):
  new_admin = _create_and_login_user(client=client, session=session, rol="Admin")

  new_institution = _create_institution(
    client=client,
    session=session,
    name="Example institution",
    description="Example",
    color="fafafa",
    logo="Example logo"
  )

  deleted_institution = client.delete("/v1/institutions/1")
  assert deleted_institution.status_code == 200

  data = deleted_institution.json()
  assert data == 1

  deleted_institution = client.delete("/v1/institutions/1")
  assert deleted_institution.status_code == 400
