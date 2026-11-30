---
title: "정렬과 투 포인터(Two Pointer) — 정올 2306"
date: 2026-11-30 00:01:00 +0900
category_slug: development
description: "정렬과 투 포인터 알고리즘을 활용하여 탐색 과정에서 불필요한 연산을 줄이는 과정을 정올 2306번 풀이로 정리한다."
tags: ["Algorithm", "Two Pointer", "Sorting", "Time Complexity", "Python", "정올"]
sample: false
math: true
---

앞에서는 누적 합 알고리즘을 활용하여 반복적으로 발생하는 연산을 줄이는 방법에 대해서 알아보았다.

이번에는 정렬과 투 포인터 알고리즘을 활용하여 탐색 과정에서 불필요한 연산을 줄여보도록 하자.

## 1. 문제 분석

[**정올 2306 — 두 용액**](https://jungol.co.kr/problem/2306)

두 용액 문제이다. 간단하게 말하면 여러 정수 중 두 수를 더했을 때 그 결과가 $$0$$에 가장 가까운 두 수를 찾으면 된다.

우선 입력 제한을 살펴보자.

| 항목 | 제한 |
|---|---|
| 전체 용액의 수 $$N$$ | $$2 \le N \le 100{,}000$$ |
| 각 용액의 특성값 | $$-1{,}000{,}000{,}000$$ 이상 $$1{,}000{,}000{,}000$$ 이하 |
| 용액의 특성값 | 모두 서로 다른 정수 |
| 출력 조건 | 두 용액의 특성값을 오름차순으로 출력 |

전체 용액의 수 $$N$$은 최대 $$100{,}000$$개까지 입력 가능하다.

앞서 학습한 초당 약 $$10^8$$번의 연산을 대략적인 기준으로 삼아 각 성장률을 비교해 보면 다음과 같다. (실제 실행 시간은 언어 특성이나 상수항에 따라 달라질 수 있다.)

$$N = 10^5$$

$$N\log_2 N \approx 1.66 \times 10^6$$

$$N^2 = 10^{10}$$

따라서 이번 문제의 목표 시간 복잡도는 $$O(N \log N)$$ 이하로 설정할 수 있다.

그렇다면 간단한 검증을 위해 우선 $$O(N^2)$$의 복잡도를 가지는 단순 이중 반복문을 작성해 보자.

## 2. 단순 풀이

```python
import sys

input = sys.stdin.readline

arrNum = int(input())
arr = list(map(int, input().split()))

sum, a, b = arr[0] + arr[1], 0, 0

for i in range(arrNum):
    for j in range(i + 1, arrNum):
        if abs(sum) > abs(arr[i] + arr[j]):
            sum = arr[i] + arr[j]
            a, b = arr[i], arr[j]

print(a, b)
```

모든 두 원소의 조합을 조회하고, 두 원소의 합이 기존에 기록한 합보다 $$0$$에 가까울 경우 해당 원소들을 저장하는 방식이다.

각 반복문에서 발생하는 비교 횟수를 계산하면 다음과 같다.

$$T(N) = (N-1) + (N-2) + \cdots + 1$$

$$T(N) = \frac{N(N-1)}{2}$$

따라서 시간 복잡도는 다음과 같다.

$$T(N) \in \Theta(N^2)$$

최대 입력 크기인 $$N = 100{,}000$$을 대입하면 약 50억($$5 \times 10^9$$) 번의 비교 연산이 발생하므로 허용 연산량을 크게 초과하게 된다.

실행시켜 보면 놀랍게도 시간 초과가 발생한다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/sorting-two-pointer-jungol-2306/2306-naive-time-limit.png' | relative_url }}"
       alt="25점 — 시간 초과 결과"
       width="1718" height="745"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 1] 25점 — 시간 초과 결과
  </figcaption>
</figure>

(늘 먹던 맛이다.)

참고로 해당 코드에는 초기 최적 조합이 그대로 정답인 경우 `a`와 `b`가 `0`으로 남는 문제도 존재한다. 또한 출력 순서를 별도로 처리하지 않았다. 이번에는 단순 탐색 방식의 연산량을 확인하는 데 집중하였다.

그렇다면 모든 경우의 수를 조회하는 것이 아니라면 어떤 방법을 사용해야 할까?

## 3. 투 포인터(Two Pointer)

이러한 경우에 주로 사용되는 알고리즘이 바로 **투 포인터(Two Pointer)**이다.

투 포인터에 대해 간단히 설명하자면, 두 개의 포인터가 특정 조건에 따라 이동하면서 필요한 값을 찾는 알고리즘이다.

여기서 포인터는 C언어에서 사용하는 메모리 주소를 의미하는 것이 아니라, 배열에서 현재 탐색하고 있는 위치를 가리키는 인덱스를 의미한다.

투 포인터의 대표적인 활용 방식은 크게 두 가지로 나눌 수 있다.

### 3.1. 같은 방향으로 이동하는 방식

조건을 만족하는 연속된 구간을 찾아야 하는 경우에 주로 사용되는 방식이다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/sorting-two-pointer-jungol-2306/two-pointer-same-direction.png' | relative_url }}"
       alt="같은 방향으로 이동하는 투 포인터 설명 도식"
       width="2172" height="724"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 2] 같은 방향으로 이동하는 투 포인터 설명 도식
  </figcaption>
</figure>

두 포인터가 같은 방향으로 이동하면서 탐색하고자 하는 구간의 범위를 조절한다.

연속된 구간 자체를 탐색하는 경우이므로 일반적으로 원본 배열을 정렬하지 않는다.

### 3.2. 서로 반대 방향으로 이동하는 방식

이번 문제처럼 특정 조건을 만족하는 원소 쌍을 찾아야 하는 경우에 사용할 수 있는 방식이다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/sorting-two-pointer-jungol-2306/two-pointer-sorted-array.png' | relative_url }}"
       alt="정렬 배열의 투 포인터 알고리즘 설명 도식"
       width="2172" height="724"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 3] 정렬 배열의 투 포인터 알고리즘 설명 도식
  </figcaption>
</figure>

배열의 양 끝에서 출발하여 특정 조건에 따라 탐색 범위를 좁혀 나간다.

이번 문제에서는 두 원소의 합에 따라 포인터를 이동시켜야 하므로 배열이 오름차순으로 정렬되어 있어야 한다.

정렬되어 있지 않다면 포인터를 이동하였을 때 두 원소의 합이 증가할지 감소할지 예측할 수 없기 때문이다. 또한 오름차순 정렬을 해 두면 왼쪽 포인터가 가리키는 값이 항상 오른쪽 포인터의 값보다 작으므로, 두 용액을 오름차순으로 출력해야 하는 조건도 자연스럽게 만족하게 된다.

따라서 우리는 우선 입력받은 배열을 오름차순으로 정렬한 후 양 끝에서 좁혀오는 방식을 사용할 예정이다.

### 3.3. 정렬과 투 포인터의 시간 복잡도

여기서 시간 복잡도를 간단하게 구해보자.

우선 파이썬에서 사용하는 `sort()` 함수의 경우 Timsort 계열의 정렬 알고리즘을 사용한다.

Timsort는 기존 데이터에서 이미 정렬되어 있는 구간을 활용하는 적응형 정렬 알고리즘이다.

| 상황 | 시간 복잡도 |
|---|---|
| 최선의 경우 | $$\Theta(N)$$ |
| 최악의 경우 | $$\Theta(N \log N)$$ |

실제 정렬 비용은 입력 배열의 상태에 따라 달라질 수 있다.

(이것 때문에 여차하면 그냥 C언어로 튈 생각 중이었음.)

이후 투 포인터 알고리즘에서는 각 포인터가 한 방향으로만 이동하고, 이미 탐색한 위치로 돌아가지 않는다.

따라서 두 포인터의 총 이동 횟수는 최대 $$N-1$$번으로 입력 크기에 비례하며, 전체 탐색 비용은 $$O(N)$$으로 제한할 수 있다.

정렬과 투 포인터의 시간 복잡도를 결합하면 다음과 같다.

$$O(N \log N) + O(N) = O(N \log N)$$

따라서 전체 알고리즘의 최악 시간 복잡도는 $$\Theta(N \log N)$$이다.

앞에서 설정한 목표 시간 복잡도에 부합하므로 해당 알고리즘을 활용하여 문제를 해결해 보자.

## 4. 투 포인터 구현

다음은 코드를 보면서 구체적인 알고리즘 설명을 진행하겠다.

```python
import sys

input = sys.stdin.readline

arrNum = int(input())
arr = list(map(int, input().split()))
arr.sort()

a, b, i, j = arr[0], arr[-1], 0, -1
total = a + b
sum = total

while arr[i] != arr[j]:
    if abs(sum) > abs(arr[i] + arr[j]):
        sum = total
        a, b = arr[i], arr[j]

    if total > 0:
        j -= 1

    elif total < 0:
        i += 1

    total = arr[i] + arr[j]

print(a, b)
```

굉장히 거지같이 짠 코드이지만 일단 대부분의 경우에는 작동한다.

어쩌겠는가. 내 새끼, 나 아니면 누가 품어주리.

로직을 보면 우선 앞에서 언급하였듯이 `sort()` 함수를 이용하여 정렬을 진행한 후, 배열의 양 끝에서 두 원소를 하나씩 더해보면서 $$0$$에 가까운 값을 찾는 방식이다.

여기서 각 변수의 역할은 다음과 같다.

| 변수 | 역할 |
|---|---|
| `i` | 왼쪽 포인터의 인덱스 (`0`에서 시작해 오른쪽으로 이동) |
| `j` | 오른쪽 포인터의 인덱스 (파이썬 음수 인덱스 `-1`에서 시작해 왼쪽으로 이동) |
| `total` | 현재 두 포인터가 가리키는 원소의 합 |
| `sum` | 지금까지 찾은 $$0$$에 가장 가까운 합 |
| `a, b` | 지금까지 찾은 최적의 두 원소 |

참고로 이 문제에서는 모든 용액의 특성값이 서로 다른 정수이고, 매 반복마다 한 포인터만 한 칸씩 이동하기 때문에 두 포인터가 교차하기 전에 반드시 같은 원소에서 만나며(`arr[i] == arr[j]`) 반복이 종료된다.

### 4.1. 포인터의 이동 기준

이때 각 포인터가 움직이는 기준은 두 원소의 합(`total`)이다.

- 두 원소의 합이 양수일 경우 오른쪽 포인터를 왼쪽으로 이동한다(`j -= 1`).
- 두 원소의 합이 음수일 경우 왼쪽 포인터를 오른쪽으로 이동한다(`i += 1`).

이유는 다음과 같다.

예를 들어 두 원소를 더했을 때 양수가 나왔다는 것은 현재 합을 감소시켜야 $$0$$에 가까워질 수 있다는 의미이다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/sorting-two-pointer-jungol-2306/two-pointer-positive-sum.png' | relative_url }}"
       alt="합이 양수일 때 투 포인터 이동 원리 설명 도식"
       width="2172" height="724"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 4] 합이 양수일 때 투 포인터 이동 원리 설명 도식
  </figcaption>
</figure>

이미 배열을 오름차순으로 정렬하였으므로 오른쪽 포인터를 왼쪽으로 이동하면 더 작은 값을 선택하여 합을 줄일 수 있다.

반대로 왼쪽 포인터를 오른쪽으로 이동하면 현재 합이 더욱 증가하므로 $$0$$에서 멀어지게 된다.

두 원소의 합이 음수인 경우에는 반대로 현재 합을 증가시켜야 하므로 왼쪽 포인터를 오른쪽으로 이동한다.

이를 수학적으로 표현해 보자.

정렬된 배열에서 왼쪽 원소를 $$A_i$$, 오른쪽 원소를 $$A_j$$라고 하면,

$$A_i + A_j > 0$$

인 경우 왼쪽 포인터를 오른쪽으로 이동하더라도($$i < k < j$$인 모든 $$k$$에 대해) 다음 관계가 성립한다.

$$A_k + A_j > A_i + A_j > 0 \quad (\text{예: } A_{i+1} + A_j > A_i + A_j > 0)$$

즉, 현재 오른쪽 원소 $$A_j$$와 아직 탐색하지 않은 왼쪽 구간($$i < k < j$$)의 어떤 원소를 조합하더라도 현재 합보다 항상 $$0$$에서 더 멀어지게 된다. 따라서 $$A_j$$는 더 이상 정답 후보로 살펴볼 필요가 없으므로 안전하게 탐색 범위에서 제외하고 오른쪽 포인터를 왼쪽으로 이동할 수 있다.

합이 음수($$A_i + A_j < 0$$)인 경우에도 동일한 원리로 $$A_i$$를 포함하는 나머지 조합들을 모두 배제하고 왼쪽 포인터를 오른쪽으로 이동할 수 있다.

이처럼 모든 원소의 조합을 조회하지 않고도 매 단계마다 한 원소의 나머지 조합을 통째로 제거할 수 있기 때문에, 투 포인터의 탐색 시간 복잡도가 $$O(N)$$이 되는 것이다.

## 5. 예상치 못한 시간 초과

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/sorting-two-pointer-jungol-2306/2306-two-pointer-time-limit.png' | relative_url }}"
       alt="70점 — 시간 초과 결과"
       width="1718" height="710"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 5] 70점 — 시간 초과 결과
  </figcaption>
</figure>

그런데 풀이가 실패했다.

처음에는 최악의 경우 $$O(N \log N)$$의 복잡도를 가지는 Timsort 알고리즘과 파이썬의 실행 성능 문제 때문인 것으로 예상하였다.

따라서 C언어로 코드를 다시 짜야 하나 고민하던 중, 정올에서는 실패한 테스트 케이스의 입력값과 정답을 확인할 수 있다는 것을 알았다.

문제가 발생한 입력을 확인하던 중 두 원소의 합이 정확히 $$0$$이 되는 경우를 발견하였다.

다시 코드를 확인해 보자.

```python
if total > 0:
    j -= 1

elif total < 0:
    i += 1
```

정답 예시가 같은 숫자(부호만 반대이고 절댓값이 같아 합이 $$0$$이 되는 두 수)인 것을 보고 코드에서 합이 $$0$$일 경우를 처리하는 로직이 따로 없다는 것을 깨달았다.

`total`이 정확히 `0`이 되면 `if total > 0`과 `elif total < 0` 어느 분기에도 해당하지 않으므로 포인터 `i`와 `j`가 전혀 이동하지 못한다. 결국 `while arr[i] != arr[j]` 조건이 계속 참으로 남아 **무한 반복**에 빠지게 되었고, 이것이 시간 초과의 진짜 원인이었다.

애초에 두 원소의 합이 $$0$$이라면 문제에서 요구하는 가장 이상적인 결과를 얻은 것이므로 더 이상 탐색을 진행할 필요가 없다. (심지어 최솟값 같으면 아무거나 골라서 적으면 된다!)

때문에 합이 $$0$$일 경우 바로 종료하는 로직을 추가하였더니 문제가 해결되었다.

## 6. 최종 코드

```python
import sys

input = sys.stdin.readline

arrNum = int(input())
arr = list(map(int, input().split()))
arr.sort()

a, b = arr[0], arr[-1]
i, j = 0, -1
total = a + b
sum = total

while arr[i] != arr[j]:
    if abs(sum) > abs(arr[i] + arr[j]):
        sum = total
        a, b = arr[i], arr[j]

    if total > 0:
        j -= 1

    elif total == 0:
        break

    elif total < 0:
        i += 1

    total = arr[i] + arr[j]

print(a, b)
```

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/sorting-two-pointer-jungol-2306/2306-accepted.png' | relative_url }}"
       alt="100점 — 정답 결과"
       width="1717" height="604"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 6] 100점 — 정답 결과
  </figcaption>
</figure>

실행 시간은 **137ms**로, 모든 테스트 케이스를 통과하였다.

사실 C언어로 풀라고 만든 것 같긴 한데 일단 문제가 해결되었으므로 넘어가자. 어차피 뒤에 플레티넘 문제도 있던데 사실 그거 파이썬으로 못 풀 것 같으니.

그때 가서 생각하도록 하자.

## 7. 개선 전후 비교

| 항목 | 단순 풀이 | 초기 투 포인터 | 최종 투 포인터 |
|---|---|---|---|
| 탐색 방식 | 모든 원소 쌍 비교 | 양 끝에서 탐색 | 양 끝에서 탐색 |
| 시간 복잡도 | $$\Theta(N^2)$$ | 무한 반복 가능 | 최악 $$\Theta(N \log N)$$ |
| 점수 | 25점 | 70점 | 100점 |
| 채점 결과 | 시간 초과 | 시간 초과 | 정답 |
| 표시된 실행 시간 | 5,000ms (시간 제한) | 5,000ms (시간 제한) | 137ms |

최종적으로 기존 풀이와 개선된 풀이의 최악 시간 복잡도를 비교하면 다음과 같다.

$$\Theta(N^2) \rightarrow \Theta(N \log N)$$

기존 방식에서는 모든 원소의 조합 $$\frac{N(N-1)}{2}$$가지를 직접 비교하였지만, 개선된 방식에서는 배열을 정렬하여 원소 간의 크기 관계를 부여하고 투 포인터를 통해 불필요한 탐색 범위를 매 단계 제거함으로써 연산량을 크게 줄일 수 있었다.

또한 시간 초과가 발생했을 때 무작정 언어 성능이나 알고리즘의 한계로 단정하기보다, 경계 조건(`total == 0`) 누락으로 인한 무한 루프처럼 구현상의 결함이 없는지 테스트 케이스를 통해 확인하는 과정의 중요성도 체감할 수 있었다.

이상으로 정렬과 투 포인터에 대한 학습을 마치고, 다음에는 단조 스택(Monotonic Stack)에 대해서 알아보자.
