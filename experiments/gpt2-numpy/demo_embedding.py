"""직접 지정한 작은 테이블로 임베딩 덧셈을 관찰한다. GPT-2 가중치가 아니다."""

import numpy as np

from embedding import embed_tokens


def main() -> None:
    # 읽기 쉬운 예시 ID다. 실제 GPT-2 토큰 ID나 토크나이저가 아니다.
    token_ids = np.array([2, 1, 2])
    token_embedding = np.array(
        [[0, 0, 0, 0], [1, 2, 3, 4], [5, 6, 7, 8]], dtype=np.float32
    )
    position_embedding = np.array(
        [[0, 0, 0, 0], [0.1, 0.1, 0.1, 0.1], [0.2, 0.2, 0.2, 0.2]],
        dtype=np.float32,
    )
    hidden = embed_tokens(token_ids, token_embedding, position_embedding)
    np.set_printoptions(precision=2, suppress=True)
    print("학습용 임베딩 예시 — 공개 가중치 및 텍스트 생성은 아직 사용하지 않습니다.")
    print("토큰 ID:", token_ids)
    print("선택한 토큰 벡터:\n", token_embedding[token_ids])
    print("위치 벡터:\n", position_embedding)
    print("두 벡터의 합:\n", hidden)
    print("출력 shape:", hidden.shape)
    print("같은 토큰 2도 위치 0과 2에서 입력 벡터가 달라집니다.")


if __name__ == "__main__":
    main()
