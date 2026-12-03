# NumPy로 따라가는 GPT-2

문장을 받아 다음 토큰을 선택하기까지의 계산을 작은 단위로 구현하는 실습이다. 모델 순전파는 NumPy로 작성하고, 이후 공개 가중치를 불러와 Hugging Face 구현과 logits를 비교한다. 현재는 **tiktoken으로 GPT-2 토큰 분할 관찰**과 **토큰 임베딩·위치 임베딩의 합**을 실행할 수 있다. BPE 직접 구현과 모델 전체 순전파는 아직 진행 전이다.

## 실행

이 디렉터리에서 실행한다. Python 3.11 이상을 사용한다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo_tokenizer.py
.venv/bin/python demo_embedding.py
.venv/bin/python -m unittest discover -v
```

가상환경과 추후 내려받을 `weights/`는 Git에서 제외한다. 실습 디렉터리는 Jekyll 빌드에서 제외한다. 토크나이저 최초 실행에는 어휘·병합 데이터 다운로드를 위한 인터넷 연결이 필요하다. 데이터는 기본적으로 `.cache/tiktoken/`에 저장하며 Git에서 제외한다. 모델 가중치는 내려받지 않는다.

## 토크나이저: 단어와 토큰 구분하기

`demo_tokenizer.py`는 영어와 한국어 문장의 문자 수, UTF-8 바이트 수, 토큰 수를 비교하고 토큰별 ID와 바이트를 출력한다. 여기서 문자 수는 Python `len(str)`로 센 코드 포인트 수이며 공백과 마침표도 포함한다.

```sh
.venv/bin/python demo_tokenizer.py "I like cats." "나는 고양이를 좋아한다."
.venv/bin/python demo_tokenizer.py "cat" " cat" "나"
```

토큰의 경계는 단어나 글자의 경계와 일치하지 않을 수 있다. GPT-2에서는 앞의 공백이 영어 단어와 한 토큰으로 묶이기도 하고, 한글 한 글자의 UTF-8 바이트가 여러 토큰에 나뉘기도 한다. 단독으로 UTF-8 해석이 안 되는 조각은 `<UTF-8 문자의 일부>`로 표시한다. 이를 잘못된 토큰이나 원문 손실로 해석하지 않도록 바이트를 모두 연결한 결과와 전체 토큰을 디코딩한 결과가 원문과 같은지 확인한다.

관찰할 질문은 세 가지다. `cat`과 ` cat`은 같은 ID인가? 한 글자인 `나`는 한 토큰인가? 영어 문장과 한국어 문장은 몇 개의 토큰이 되는가? 이 결과로 모든 언어와 토크나이저의 효율을 일반화하지 않는다.

Python 3.14.7, tiktoken 0.14.0의 `gpt2` 인코딩으로 실행한 결과는 다음과 같다. 모든 입력에서 바이트 연결과 전체 디코딩으로 원문이 복원됨을 확인했다.

| 입력 | 문자 수 | UTF-8 바이트 수 | 토큰 수 |
| --- | ---: | ---: | ---: |
| `I like cats.` | 12 | 12 | 4 |
| `나는 고양이를 좋아한다.` | 13 | 33 | 29 |
| `cat` | 3 | 3 | 1 |
| ` cat` | 4 | 4 | 1 |
| `나` | 1 | 3 | 3 |

`cat`의 ID는 9246이고 ` cat`의 ID는 3797이다. `나`의 ID는 `[167, 224, 246]`이며 각 토큰의 바이트 `eb`, `82`, `98`을 합쳐야 원래 글자가 된다.

이번 실습은 기존 GPT-2 토크나이저를 사용하는 단계다. 다음에는 작은 데이터에서 이웃한 쌍을 세고 합치는 BPE를 직접 구현한다. 토크나이저의 병합 규칙을 배우는 과정과, LLM이 다음 토큰을 예측하도록 가중치를 학습하는 과정은 구분한다.

API와 바이트 디코딩 동작은 [tiktoken 공식 저장소](https://github.com/openai/tiktoken)와 [Encoding 구현](https://github.com/openai/tiktoken/blob/main/tiktoken/core.py)을 참고한다.

## 전체 흐름과 현재 위치

```text
문장 → [토크나이저] → 토큰 ID ← 현재 실습
  → [토큰 임베딩 + 위치 임베딩] ← 작은 예제 구현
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

임베딩 예제는 계산을 읽기 쉽도록 어휘 3개, 위치 3개, 차원 4개로 줄이고 값을 직접 지정했다. 이 임베딩 테이블은 실제 GPT-2 토큰 ID와 연결하지 않는다. 아직 logits를 계산하거나 문장을 생성하지 않는다.

## 첫 실습: ID에서 벡터로

`embedding.py`의 핵심은 다음 두 줄이다.

```python
positions = np.arange(token_ids.size)
return token_embedding[token_ids] + position_embedding[positions]
```

토큰 ID는 크기 자체에 의미가 있는 측정값이 아니라 테이블의 행 번호다. ID로 벡터를 꺼내고, 해당 위치의 벡터를 원소별로 더한다. 위치는 0부터 시작한다. 이 단계에서는 다른 토큰의 정보를 섞지 않는다.

`demo_embedding.py`에서 첫 번째와 세 번째 토큰은 모두 ID 2다. 토큰 벡터는 같지만 위치 벡터가 달라 최종 입력 벡터도 다르다. ID 순서를 바꾸거나 위치 테이블을 0으로 바꿔 결과를 관찰할 수 있다.

## 이어갈 구현

1. 전체 흐름과 임베딩 덧셈을 작은 예제로 확인한다.
2. **현재:** tiktoken의 GPT-2 인코딩으로 한국어·영어 토큰을 비교한다. 다음은 BPE 직접 구현이다.
3. Q·K·V, 스케일링, causal mask, multi-head attention과 어텐션 맵을 구현한다.
4. LayerNorm·잔차 연결·FFN을 조립하고 공개 가중치로 Hugging Face와 logits 최대 오차를 기록한다.
5. greedy·temperature 0.1/1.0/2.0·top-k·top-p와 스케일링·마스크·잔차 제거 실험을 수행한다.
6. 다음 토큰 예측 손실·SFT·RLHF·DPO를 정리하고 손실을 계산한 뒤 실제 결과를 블로그 본문에 반영한다.

각 단계는 실행 결과를 확인한 뒤 진행한다. GPT-2 모델과 공개 가중치의 출처는 [openai-community/gpt2](https://huggingface.co/openai-community/gpt2)다.
