import asyncio
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from db.models.CaseResearchPapers import CaseResearchPaper
from schemas.paper import PaperCreateInput
from services import paper_services


def paper_input(**overrides):
    """
    Build valid research paper input data for tests.

    Args:
        overrides: Optional field values to override.
    Returns:
        A PaperCreateInput instance.
    """
    data = {
        "title": "MRI tumor segmentation",
        "published_at": date(2024, 1, 1),
    }
    data.update(overrides)
    return PaperCreateInput(**data)


def test_user_id_converts_string_to_uuid(user):
    """
    Check that the helper converts the user's ID to a UUID.

    Args:
        user: Fake authenticated user.
    Returns:
        None.
    """
    assert paper_services._user_id(user) == uuid.UUID(user.id)


def test_create_paper_saves_paper(db, user):
    """
    Check that a research paper is created without a case link.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
    Returns:
        None.
    """
    result = asyncio.run(
        paper_services.create_paper(paper_input(), user, db)
    )

    assert result.title == "MRI tumor segmentation"
    assert str(result.user_id) == user.id
    db.add.assert_called_once_with(result)
    db.flush.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_create_paper_with_case_adds_link(db, user, scalar_result):
    """
    Check that supplying a case ID creates a case-paper link.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    case_id = uuid.uuid4()
    db.execute.return_value = scalar_result(SimpleNamespace(id=case_id))

    asyncio.run(
        paper_services.create_paper(
            paper_input(case_id=case_id, relevance_note="Similar case"),
            user,
            db,
        )
    )

    assert db.add.call_count == 2
    link = db.add.call_args_list[1].args[0]
    assert isinstance(link, CaseResearchPaper)
    assert link.case_id == case_id
    assert link.relevance_note == "Similar case"


def test_create_paper_missing_case_raises_404(db, user, scalar_result):
    """
    Check that linking a paper to a missing case raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            paper_services.create_paper(
                paper_input(case_id=uuid.uuid4()),
                user,
                db,
            )
        )

    assert error.value.status_code == 404


def test_delete_paper_deletes_paper(db, user, scalar_result):
    """
    Check that an existing paper is deleted.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    paper = SimpleNamespace(id=uuid.uuid4())
    db.execute.side_effect = [scalar_result(paper), SimpleNamespace()]

    result = asyncio.run(
        paper_services.delete_paper(paper.id, user, db)
    )

    assert result is True
    db.delete.assert_called_once_with(paper)
    db.commit.assert_called_once()


def test_delete_paper_missing_raises_404(db, user, scalar_result):
    """
    Check that deleting a missing paper raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            paper_services.delete_paper(uuid.uuid4(), user, db)
        )

    assert error.value.status_code == 404


def test_get_paper_returns_paper(db, user, scalar_result):
    """
    Check that a single paper is returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    paper = SimpleNamespace(id=uuid.uuid4(), title="MRI tumor segmentation")
    db.execute.return_value = scalar_result(paper)

    result = asyncio.run(
        paper_services.get_paper(paper.id, user, db)
    )

    assert result == paper


def test_get_paper_missing_raises_404(db, user, scalar_result):
    """
    Check that getting a missing paper raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            paper_services.get_paper(uuid.uuid4(), user, db)
        )

    assert error.value.status_code == 404


def test_get_papers_returns_papers(db, user, scalars_result):
    """
    Check that the user's papers are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    papers = [SimpleNamespace(title="Paper 1"), SimpleNamespace(title="Paper 2")]
    db.execute.return_value = scalars_result(papers)

    result = asyncio.run(paper_services.get_papers(user, db))

    assert result == papers


def test_get_case_papers_returns_links(db, user, scalar_result, scalars_result):
    """
    Check that papers linked to a case are returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        scalars_result: Factory for fake list query results.
    Returns:
        None.
    """
    case_id = uuid.uuid4()
    links = [SimpleNamespace(relevance_note="Similar case")]
    db.execute.side_effect = [scalar_result(case_id), scalars_result(links)]

    result = asyncio.run(
        paper_services.get_case_papers(case_id, user, db)
    )

    assert result == links


def test_get_case_papers_missing_case_raises_404(db, user, scalar_result):
    """
    Check that a missing case raises a 404 error.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    db.execute.return_value = scalar_result(None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            paper_services.get_case_papers(uuid.uuid4(), user, db)
        )

    assert error.value.status_code == 404


def test_get_paper_pdf_path_returns_existing_file(
    db, user, scalar_result, tmp_path, monkeypatch
):
    """
    Check that an existing stored PDF path is returned with its title.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Temporary directory.
        monkeypatch: Pytest environment patcher.
    Returns:
        None.
    """
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setenv("PAPER_STORAGE_DIR", str(tmp_path))
    paper = SimpleNamespace(
        id=uuid.uuid4(),
        title="MRI tumor segmentation",
        pdf_storage_key="paper.pdf",
    )
    db.execute.return_value = scalar_result(paper)

    path, title = asyncio.run(
        paper_services.get_paper_pdf_path(paper.id, user, db)
    )

    assert path == pdf.resolve()
    assert title == "MRI tumor segmentation"


def test_get_paper_pdf_path_rejects_traversal(
    db, user, scalar_result, tmp_path, monkeypatch
):
    """
    Check that a storage key escaping the storage directory is rejected.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
        tmp_path: Temporary directory.
        monkeypatch: Pytest environment patcher.
    Returns:
        None.
    """
    monkeypatch.setenv("PAPER_STORAGE_DIR", str(tmp_path / "papers"))
    paper = SimpleNamespace(
        id=uuid.uuid4(),
        title="MRI tumor segmentation",
        pdf_storage_key="../secret.pdf",
    )
    db.execute.return_value = scalar_result(paper)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            paper_services.get_paper_pdf_path(paper.id, user, db)
        )

    assert error.value.status_code == 400


def test_get_paper_source_url_returns_url(db, user, scalar_result):
    """
    Check that a valid source URL is returned.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    paper = SimpleNamespace(
        id=uuid.uuid4(),
        title="MRI tumor segmentation",
        source_url="https://example.com/paper",
    )
    db.execute.return_value = scalar_result(paper)

    result = asyncio.run(
        paper_services.get_paper_source_url(paper.id, user, db)
    )

    assert result == "https://example.com/paper"


def test_get_paper_source_url_rejects_invalid_url(db, user, scalar_result):
    """
    Check that a non-http source URL is rejected.

    Args:
        db: Fake database session.
        user: Fake authenticated user.
        scalar_result: Factory for fake scalar query results.
    Returns:
        None.
    """
    paper = SimpleNamespace(
        id=uuid.uuid4(),
        title="MRI tumor segmentation",
        source_url="ftp://example.com/paper",
    )
    db.execute.return_value = scalar_result(paper)

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            paper_services.get_paper_source_url(paper.id, user, db)
        )

    assert error.value.status_code == 400
