import pytest
from hypothesis import given, strategies as st
from app.core.redis import haversine_distance
from app.core.security import create_access_token, decode_access_token


@given(
    lat1=st.floats(min_value=-90.0, max_value=90.0),
    lon1=st.floats(min_value=-180.0, max_value=180.0),
    lat2=st.floats(min_value=-90.0, max_value=90.0),
    lon2=st.floats(min_value=-180.0, max_value=180.0)
)
def test_fuzz_haversine_distance_bounds(lat1, lon1, lat2, lon2):
    """Property test: Haversine distance should never crash and always return a non-negative float."""
    dist = haversine_distance(lat1, lon1, lat2, lon2)
    assert isinstance(dist, float)
    assert dist >= 0.0


@given(
    user_id=st.integers(min_value=1, max_value=1000000),
    role=st.sampled_from(["user", "driver"])
)
def test_fuzz_jwt_creation_and_decoding(user_id, role):
    """Property test: JWT encoding and decoding should preserve user_id and role identically."""
    token = create_access_token(subject=user_id, role=role)
    payload = decode_access_token(token)
    assert payload is not None
    assert int(payload["sub"]) == user_id
    assert payload["role"] == role
