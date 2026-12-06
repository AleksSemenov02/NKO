import pytest

from app.domain.common.exceptions import DomainValidationError
from app.domain.projects.value_objects import GrantId, Pseudonym


def test_pseudonym_valid_and_normalized():
    assert Pseudonym("P-0A1B2C3D").value == "P-0a1b2c3d"


@pytest.mark.parametrize(
    "bad", ["Иванов Иван", "P-123", "p-0a1b2c3d", "P-0a1b2c3z", "P-0a1b2c3d4", "P-0a1b2c3d\n"]
)
def test_pseudonym_invalid(bad):
    with pytest.raises(DomainValidationError):
        Pseudonym(bad)


@pytest.mark.parametrize("bad", ["FPG-2026-1", "ФПГ-26-1", "ФПГ-2026-", "ФПГ-2026-1a"])
def test_grant_id_invalid(bad):
    with pytest.raises(DomainValidationError):
        GrantId(bad)


def test_grant_id_valid():
    assert GrantId("ФПГ-2026-123456").value == "ФПГ-2026-123456"
