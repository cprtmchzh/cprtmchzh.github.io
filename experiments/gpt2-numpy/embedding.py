"""GPT-2의 입력 임베딩: 단일 시퀀스, 위치 0부터, NumPy 연산만 사용."""

import numpy as np


def embed_tokens(
    token_ids: np.ndarray,
    token_embedding: np.ndarray,
    position_embedding: np.ndarray,
) -> np.ndarray:
    """(T,) 토큰 ID를 (T, D) 벡터로 변환한다. 배치와 KV 캐시는 아직 없다."""
    token_ids = np.asarray(token_ids)
    if token_ids.ndim != 1 or token_ids.size == 0:
        raise ValueError("token_ids는 비어 있지 않은 1차원 배열이어야 합니다.")
    if not np.issubdtype(token_ids.dtype, np.integer):
        raise TypeError("token_ids에는 정수 ID만 사용할 수 있습니다.")
    if token_embedding.ndim != 2 or position_embedding.ndim != 2:
        raise ValueError("임베딩 테이블은 2차원 배열이어야 합니다.")
    if token_embedding.shape[1] != position_embedding.shape[1]:
        raise ValueError("토큰과 위치 임베딩의 벡터 차원이 같아야 합니다.")
    if np.any(token_ids < 0) or np.any(token_ids >= token_embedding.shape[0]):
        raise ValueError("토큰 ID가 어휘 범위를 벗어났습니다.")
    if token_ids.size > position_embedding.shape[0]:
        raise ValueError("입력이 위치 임베딩의 최대 길이를 초과했습니다.")

    positions = np.arange(token_ids.size)
    return token_embedding[token_ids] + position_embedding[positions]
