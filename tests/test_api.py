import os
from pathlib import Path

os.environ["LLM_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///./test_data_extraction.db"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

client = TestClient(app)
SAMPLE_DIR = Path(__file__).parent.parent / "sample_data"


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_upload_price_list_csv():
    with open(SAMPLE_DIR / "price_list_sample.csv", "rb") as f:
        response = client.post(
            "/documents/upload",
            data={"document_type": "price_list"},
            files={"file": ("price_list_sample.csv", f, "text/csv")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["document"]["status"] == "processed"
    assert body["document"]["items_extracted"] == 8
    assert len(body["price_items"]) == 8


def test_upload_quote_csv():
    with open(SAMPLE_DIR / "quote_sample.csv", "rb") as f:
        response = client.post(
            "/documents/upload",
            data={"document_type": "quote"},
            files={"file": ("quote_sample.csv", f, "text/csv")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["document"]["items_extracted"] == 4
    assert len(body["quote_items"]) == 4


def test_upload_price_list_pdf():
    with open(SAMPLE_DIR / "price_list_sample.pdf", "rb") as f:
        response = client.post(
            "/documents/upload",
            data={"document_type": "price_list"},
            files={"file": ("price_list_sample.pdf", f, "application/pdf")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["document"]["items_extracted"] == 5


def test_reject_unsupported_file_type():
    response = client.post(
        "/documents/upload",
        data={"document_type": "price_list"},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400


def test_list_documents_after_upload():
    with open(SAMPLE_DIR / "price_list_sample.csv", "rb") as f:
        client.post(
            "/documents/upload",
            data={"document_type": "price_list"},
            files={"file": ("price_list_sample.csv", f, "text/csv")},
        )
    response = client.get("/documents")
    assert response.status_code == 200
    assert len(response.json()) == 1
