# NumPy로 따라가는 GPT-2

문장을 받아 다음 토큰을 선택하기까지의 계산을 작은 단위로 구현하는 실습이다. 모델 순전파는 NumPy로 작성하고, 이후 공개 가중치를 불러와 Hugging Face 구현과 logits를 비교한다. 현재 구현 범위는 **토큰 임베딩과 위치 임베딩의 합**이다.

## 실행

이 디렉터리에서 실행한다. Python 3.11 이상을 사용한다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo_embedding.py
.venv/bin/python -m unittest discover -v
```

가상환경과 추후 내려받을 `weights/`는 Git에서 제외한다. 실습 디렉터리는 Jekyll 빌드에서 제외한다.

## 전체 흐름과 현재 위치

```text
문장 → 토크나이저 → 토큰 ID
  → [토큰 임베딩 + 위치 임베딩] ← 현재 구현
  → 트랜스포머 블록 × 12 → 최종 LayerNorm
  → 어휘별 logits → 다음 토큰 선택 → 입력에 붙여 반복
```

GPT-2 small의 어휘 수 V=50,257, 최대 위치 수=1,024, 임베딩 차원 D=768, 블록 수=12, 헤드 수=12는 [공개 설정](https://huggingface.co/openai-community/gpt2/blob/main/config.json)을 기준으로 한다. 아래 T는 입력 토큰 수다.

| 대상 | 실제 모델의 shape | 의미 |
| --- | --- | --- |
| 토큰 ID | `(T,)` | 어휘 테이블에서 찾을 행 번호 |
| 토큰 임베딩 테이블 | `(50257, 768)` | 토큰별 학습된 벡터 |
| 위치 임베딩 테이블 | `(1024, 768)` | 위치별 학습된 벡터 |
| 두 임베딩을 더한 입력 | `(T, 768)` | 트랜스포머 블록에 전달할 벡터 |
| 최종 logits | `(T, 50257)` | 각 위치에서 다음 토큰 후보에 부여한 점수 |

이번 예제는 계산을 읽기 쉽도록 어휘 3개, 위치 3개, 차원 4개로 줄이고 값을 직접 지정했다. 실제 가중치나 토큰 분할 결과가 아니며, 아직 logits를 계산하거나 문장을 생성하지 않는다.

## 첫 실습: ID에서 벡터로

`embedding.py`의 핵심은 다음 두 줄이다.

```python
positions = np.arange(token_ids.size)
return token_embedding[token_ids] + position_embedding[positions]
```

토큰 ID는 크기 자체에 의미가 있는 측정값이 아니라 테이블의 행 번호다. ID로 벡터를 꺼내고, 해당 위치의 벡터를 원소별로 더한다. 위치는 0부터 시작한다. 이 단계에서는 다른 토큰의 정보를 섞지 않는다.

`demo_embedding.py`에서 첫 번째와 세 번째 토큰은 모두 ID 2다. 토큰 벡터는 같지만 위치 벡터가 달라 최종 입력 벡터도 다르다. ID 순서를 바꾸거나 위치 테이블을 0으로 바꿔 결과를 관찰할 수 있다.

## 이어갈 구현

1. **현재:** 전체 흐름과 임베딩 덧셈을 작은 예제로 확인한다.
2. tiktoken의 GPT-2 인코딩으로 한국어·영어 토큰을 비교하고 BPE를 직접 구현한다.
3. Q·K·V, 스케일링, causal mask, multi-head attention과 어텐션 맵을 구현한다.
4. LayerNorm·잔차 연결·FFN을 조립하고 공개 가중치로 Hugging Face와 logits 최대 오차를 기록한다.
5. greedy·temperature 0.1/1.0/2.0·top-k·top-p와 스케일링·마스크·잔차 제거 실험을 수행한다.
6. 다음 토큰 예측 손실·SFT·RLHF·DPO를 정리하고 손실을 계산한 뒤 실제 결과를 블로그 본문에 반영한다.

각 단계는 실행 결과를 확인한 뒤 진행한다. GPT-2 모델과 공개 가중치의 출처는 [openai-community/gpt2](https://huggingface.co/openai-community/gpt2)다.
