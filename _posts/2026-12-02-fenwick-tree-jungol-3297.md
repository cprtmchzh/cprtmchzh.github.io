---
title: "펜윅 트리(Fenwick Tree) — 정올 3297"
date: 2026-12-02 00:02:00 +0900
category_slug: development
description: "정올 3297번을 풀며 누적 합 방식의 갱신 비용을 펜윅 트리로 개선하고, 구간 합 조회와 원소 변경의 시간 복잡도를 정리한다."
tags: ["Algorithm", "Fenwick Tree", "Prefix Sum", "Time Complexity", "Python", "정올"]
sample: false
math: true
---

## 1. 정올 3297 — 구간의 합(PURQ) 1

[**문제 링크**](https://jungol.co.kr/problem/3297)

마지막 문제인 3297번 구간의 합(PURQ) 1을 풀어보자. 여기서 PURQ는 **Point Update, Range Query**(단일 원소 변경, 구간 합 조회)를 의미한다.

간단하게 말하면 하나의 배열에 대하여 다음 두 가지 명령을 반복적으로 수행하는 문제이다.

- **명령 1 (`1 idx nd`):** 특정 위치(`idx`)의 값을 `nd`로 변경한다.
- **명령 2 (`2 st ed`):** 특정 구간(`[st, ed]`)의 합을 출력한다.

문제의 입력 조건은 다음과 같다.

| 항목 | 최댓값 |
|---|---:|
| 배열의 크기 $$N$$ | $$1{,}000{,}000$$ |
| 원소의 절댓값 | $$1{,}000{,}000$$ |
| 명령의 개수 $$M$$ | $$300{,}000$$ |

보통 배열의 크기가 $$1{,}000{,}000$$이라면 목표 시간 복잡도를 $$O(N \log N)$$ 또는 $$O(N)$$으로 가정하겠지만, 해당 문제에서는 명령의 개수 $$M$$ 또한 함께 고려해야 한다.

이전에 풀이를 진행했던 누적 합 알고리즘은 초기 배열을 구성하는 데 $$\Theta(N)$$, 구간 합을 조회하는 데 $$\Theta(1)$$의 시간 복잡도를 가진다.

그러나 이번 문제에서는 중간에 배열의 값이 계속 바뀌므로 변경될 때마다 누적 합을 갱신해야 한다.

초당 약 $$10^8$$번의 연산을 대략적인 기준으로 삼아 연산 규모를 비교해 보자. (실제 수행 시간은 언어 특성이나 상수항에 따라 달라질 수 있다.)

기존과 같은 누적 합 방식을 사용하면 최악의 경우 다음과 같은 규모의 연산이 발생한다.

$$NM = 10^6 \times 3 \times 10^5 = 3 \times 10^{11}$$

반면 다음과 같은 복잡도를 달성할 수 있다면 허용 연산량 범위 안에 들어오게 된다.

$$(N + M)\log_2 N \approx 2.59 \times 10^7$$

따라서 이번 문제에서는 $$O((N+M)\log N)$$을 목표 시간 복잡도로 설정해 보도록 하자.

## 2. 단순 풀이 — 누적 합

```python
import sys

input = sys.stdin.readline

def prefixSum(st, ed):
    sum = arrSum[ed] - arrSum[st - 1]

    return sum

arrNum = int(input())
arr = list(map(int, input().split()))
arrSum = [0]

for i in range(arrNum):
    arrSum.append(arrSum[i] + arr[i])

count = int(input())

for i in range(count):
    command, a, b = map(int, input().split())

    if command == 1:
        idx, nd = a, b
        arr[idx - 1] = nd
        arrSum = [0]

        for i in range(arrNum):
            arrSum.append(arrSum[i] + arr[i])

    else:
        print(prefixSum(a, b))
```

다음은 이전에 활용했던 누적 합 알고리즘을 사용한 풀이이다.

기존 알고리즘에 배열의 값이 변경될 때마다 누적 합 배열(`arrSum`)을 처음부터 다시 계산하는 로직을 추가하였다.

| 작업 | 시간 복잡도 |
|---|---|
| 초기 누적 합 구성 | $$\Theta(N)$$ |
| 원소 변경 및 누적 합 갱신 | $$\Theta(N)$$ |
| 구간 합 조회 | $$\Theta(1)$$ |
| **전체 최악 시간 복잡도** | **$$\Theta(NM)$$** |

**제출 결과: 0점 — 시간 초과**

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/fenwick-tree-jungol-3297/3297-prefix-sum-time-limit.png' | relative_url }}"
       alt="정올 3297 누적 합 풀이의 0점 시간 초과 채점 화면"
       width="1715" height="597"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 1] 정올 3297 누적 합 풀이 — 0점, 시간 초과
  </figcaption>
</figure>

보다시피 시간 초과가 발생한다.

누적 합 알고리즘 자체는 조회 시 매우 효율적이지만, 값이 바뀔 때마다 $$\Theta(N)$$의 비용으로 누적 합을 반복적으로 다시 구성하다 보니 결국 요구하는 시간 복잡도를 초과하게 된다.

그렇다면 어떻게 해야 원소 변경과 구간 합 조회를 모두 빠르게 처리할 수 있을까?

대표적으로 세그먼트 트리(Segment Tree) 또는 **펜윅 트리(Fenwick Tree)**를 사용할 수 있다. 해당 글에서는 구현이 간결하고 메모리 효율이 좋은 펜윅 트리를 이용하여 문제 해결을 진행하고자 한다.

## 3. 펜윅 트리(Fenwick Tree)

펜윅 트리는 **바이너리 인덱스 트리(Binary Indexed Tree, BIT)**라고도 불리는 자료구조이다.

기존 누적 합과 달리 각 인덱스에 처음부터의 전체 누적 합이 아닌 **특정 범위의 부분 합**만 저장한다.

이를 통해 배열의 값이 변경되더라도 전체 배열을 다시 계산할 필요 없이, 해당 원소를 포함하는 일부 구간의 합만 골라서 갱신할 수 있다.

### 3.1. 구간 저장 구조

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/fenwick-tree-jungol-3297/fenwick-structure.png' | relative_url }}"
       alt="각 인덱스가 담당하는 구간과 Lowbit 길이를 나타낸 펜윅 트리 구조"
       width="1440" height="650"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 2] 펜윅 트리의 구간 저장 구조 설명 도식
  </figcaption>
</figure>

위와 같이 펜윅 트리는 인덱스마다 서로 다른 크기의 구간 합을 저장한다.

예를 들어 `tree[4]`에는 `1~4`번 원소의 합을, `tree[6]`에는 `5~6`번 원소의 합을 저장한다.

세그먼트 트리에서는 원소가 16개인 완전 이진 트리를 구성할 경우 총 31개의 노드가 필요하지만, 펜윅 트리는 16개의 인덱스만으로 구간 합을 관리할 수 있다. 실제 구현에서는 1-based 인덱스를 사용하기 위해 $$N+1$$ 크기의 배열을 사용한다.

그렇다면 각 인덱스가 담당하는 구간의 크기는 어떻게 결정하는 것일까?

### 3.2. Lowbit

펜윅 트리는 인덱스를 이진수로 표현했을 때 **가장 오른쪽에 존재하는 `1` 비트의 자릿값**을 이용한다.

이를 **Lowbit**라고 하며, 컴퓨터의 음수 표현 방식인 2의 보수와 비트 AND 연산을 이용하여 다음과 같이 구할 수 있다.

```python
idx & -idx
```

예를 들어 `6`을 4비트 이진수로 표현하면 `0110`이고, 2의 보수인 `-6`은 `1010`이다. 두 값에 비트 AND 연산을 수행하면 가장 오른쪽의 `1` 비트만 남아 `0010`(십진수 `2`)을 얻을 수 있다.

| 인덱스 | 이진수 | Lowbit | 저장 구간 |
|---:|---|---:|---|
| 3 | `0011` | 1 | `[3, 3]` |
| 4 | `0100` | 4 | `[1, 4]` |
| 6 | `0110` | 2 | `[5, 6]` |
| 8 | `1000` | 8 | `[1, 8]` |

즉, 인덱스 $$i$$가 저장하는 구간은 $$i$$에서 끝나는 $$\text{Lowbit}(i)$$개의 원소로 이루어진 다음 범위이다.

$$[i - \text{Lowbit}(i) + 1,\ i]$$

펜윅 트리에서는 이러한 비트 연산을 통해 조회 및 갱신 과정에서 다음으로 접근해야 하는 인덱스를 결정한다.

### 3.3. 구간 합 조회

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/fenwick-tree-jungol-3297/fenwick-query.png' | relative_url }}"
       alt="인덱스 7, 6, 4를 조회한 누적 합에서 인덱스 2의 누적 합을 빼는 과정"
       width="1440" height="690"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 3] 펜윅 트리의 구간 합 조회 과정 설명 도식
  </figcaption>
</figure>

예를 들어 `1`번부터 `7`번까지의 누적 합을 구한다고 가정해 보자.

우선 `7`번 인덱스에 저장된 값을 더하고, 현재 인덱스에서 Lowbit만큼 빼는 작업을 인덱스가 `0`이 될 때까지 반복한다.

```python
ed -= (ed & -ed)
```

이 과정을 따라가면 `7(0111)` → `6(0110)` → `4(0100)` → `0` 순서로 이동하게 된다. 따라서 `7`번(`[7, 7]`), `6`번(`[5, 6]`), `4`번(`[1, 4]`) 인덱스에 저장된 구간 합만 더하면 `1`번부터 `7`번까지의 누적 합을 구할 수 있다.

특정 구간 `[st, ed]`의 합은 기존 누적 합 알고리즘과 동일한 방식으로 계산한다. (위 그림의 예시처럼 구간 `[3, 7]`의 합은 `prefixSum(7) - prefixSum(2)`로 구한다.)

$$\text{Sum}(st, ed) = \text{PrefixSum}(ed) - \text{PrefixSum}(st - 1)$$

각 조회 과정에서는 반복마다 인덱스의 가장 낮은 `1` 비트를 하나씩 제거하므로, $$N$$의 이진수 자릿수 이하인 최악 $$O(\log N)$$의 시간 복잡도를 가진다.

### 3.4. 원소 값 변경

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/fenwick-tree-jungol-3297/fenwick-update.png' | relative_url }}"
       alt="세 번째 원소를 3에서 10으로 변경하고 인덱스 3, 4, 8에 변경량을 더하는 과정"
       width="1440" height="710"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 4] 펜윅 트리의 원소 값 변경 과정 설명 도식
  </figcaption>
</figure>

원소의 값을 변경할 때는 반대로 현재 인덱스에 Lowbit만큼 더하면서 해당 원소를 포함하는 상위 구간으로 이동한다.

```python
idx += (idx & -idx)
```

예를 들어 `3`번 원소의 값을 `3`에서 `10`으로 변경한다면 해당 원소를 포함하는 `3`번, `4`번, `8`번 인덱스의 구간 합에 변경량인 `7`을 더하면 된다.

이때 새로운 값을 직접 더하거나 덮어쓰는 것이 아니라 **기존 값과 새로운 값의 차이(변경량)**를 더해야 한다는 점에 주의해야 한다.

인덱스에 Lowbit를 더할 때마다 가장 오른쪽의 `1` 비트가 왼쪽 상위 비트로 올라가므로, 원소 변경 역시 배열의 크기 $$N$$을 넘지 않는 선에서 최악 $$O(\log N)$$의 시간 복잡도로 수행할 수 있다.

## 4. 개선된 풀이 — 펜윅 트리

```python
import sys

input = sys.stdin.readline

def updateSum(idx, nd):
    while idx <= arrNum:
        fenwickTree[idx] += nd
        idx += (idx & -idx)

    return 0

def prefixSum(ed):
    result = 0

    while ed > 0:
        result += fenwickTree[ed]
        ed -= (ed & -ed)

    return result

def sum(st, ed):
    return prefixSum(ed) - prefixSum(st - 1)

arrNum = int(input())
arr = list(map(int, input().split()))
fenwickTree = [0] * (arrNum + 1)

for i in range(1, arrNum + 1):
    updateSum(i, arr[i - 1])

count = int(input())

for i in range(count):
    command, a, b = map(int, input().split())

    if command == 1:
        updateSum(a, b - arr[a - 1])
        arr[a - 1] = b

    else:
        print(sum(a, b))
```

로직에 대해 간단히 리뷰하자면, 최초 입력 시 `updateSum()`을 $$N$$번 호출하여 펜윅 트리를 구성한다.

이후 명령에 따라 `updateSum()`을 호출하여 원소의 변경량(`b - arr[a - 1]`)을 반영하거나, `prefixSum()`을 두 번 호출하여 특정 구간의 합을 구한다. 이때 값이 변경되면 다음 갱신에서도 올바른 변경량을 계산할 수 있도록 원본 배열 `arr[a - 1]` 역시 새 값 `b`로 함께 갱신해 주어야 한다.

구현할 때 주의할 점은 원본 배열은 `0`번부터 시작하지만 펜윅 트리는 `1`번부터 시작한다는 점이다.

`0`에 대해 Lowbit를 구하면 `0`이 나오기 때문에 갱신 과정에서 무한 루프에 빠질 수도 있다. 덕분에 구현하면서 인덱스를 좀 헷갈렸다.

### 4.1. 시간 복잡도

| 작업 | 시간 복잡도 |
|---|---|
| 초기 펜윅 트리 구성 | $$\Theta(N \log N)$$ |
| 원소 변경 | $$O(\log N)$$ |
| 누적 합 조회 | $$O(\log N)$$ |
| 구간 합 조회 | $$O(\log N)$$ |
| **전체 최악 시간 복잡도** | **$$\Theta((N+M)\log N)$$** |
| **전체 공간 복잡도** | **$$\Theta(N)$$** |

해당 방식을 사용할 경우 기존 누적 합보다 구간 합 조회 비용은 $$\Theta(1)$$에서 $$O(\log N)$$으로 소폭 증가하지만, 값이 변경될 때마다 발생하던 $$\Theta(N)$$의 전체 누적 합 재계산 연산을 $$O(\log N)$$으로 대폭 줄일 수 있다.

결과적으로 전체 최악 시간 복잡도는 다음과 같이 개선된다.

$$
\Theta(NM) \rightarrow \Theta((N+M)\log N)
$$

참고로 펜윅 트리의 초기 구성도 각 노드가 자신의 바로 위 부모(`i + (i & -i)`)에게 값을 한 번씩만 전달하는 방식을 활용하면 $$O(N)$$으로 개선할 수 있다.

### 4.2. 제출 결과

**100점 — 정답 (5,765ms)**

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/fenwick-tree-jungol-3297/3297-accepted.png' | relative_url }}"
       alt="정올 3297 펜윅 트리 풀이의 100점 정답 채점 화면"
       width="1715" height="468"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 5] 정올 3297 펜윅 트리 풀이 — 100점, 정답
  </figcaption>
</figure>

제출하면 정답으로 된다.

이론상 연산 규모는 약 $$2.59 \times 10^7$$ 수준이지만 파이썬 환경에서 100만 개 원소 초기화와 30만 개 명령을 처리하다 보니 실제 실행 시간은 `5,765ms`로 제한 시간(`8,000ms`)의 상당 부분을 사용하였다. 이를 통해 초당 $$10^8$$번 기준은 어디까지나 대략적인 추정치이며, 언어 특성과 상수항이 실제 실행 시간에 큰 영향을 미친다는 점도 함께 체감할 수 있었다.

## 5. 개선 전후 비교

| 항목 | 일반 누적 합 | 펜윅 트리 |
|---|---|---|
| 초기 구성 | $$\Theta(N)$$ | $$\Theta(N \log N)$$ |
| 원소 변경 | $$\Theta(N)$$ | $$O(\log N)$$ |
| 구간 합 조회 | $$\Theta(1)$$ | $$O(\log N)$$ |
| 전체 최악 시간 복잡도 | $$\Theta(NM)$$ | $$\Theta((N+M)\log N)$$ |
| 전체 공간 복잡도 | $$\Theta(N)$$ | $$\Theta(N)$$ |
| 점수 | 0점 | 100점 |
| 채점 결과 | 시간 초과 | 정답 |
| 표시된 실행 시간 | 8,000ms (시간 제한) | 5,765ms |

이번 문제에서는 단순히 특정 연산 하나의 시간 복잡도를 최소화하는 것보다 전체적으로 발생하는 연산 비용의 균형을 고려하는 것이 중요하다는 것을 확인할 수 있었다.

기존 누적 합은 조회 자체만 놓고 보면 펜윅 트리보다 빠르지만, 값이 빈번하게 변경되는 환경에서는 오히려 비효율적이다.

결국 입력의 크기뿐만 아니라 어떤 연산이 얼마나 반복되는지에 따라서도 적절한 알고리즘과 자료구조를 선택할 필요가 있다.

아무튼 마지막 문제까지 해결하였다.
