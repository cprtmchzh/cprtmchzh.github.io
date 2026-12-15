---
title: "EIP-2124 & EIP-6122: 이더리움 ForkID"
date: 2026-12-15 00:00:00 +0900
category_slug: technical-writing
description: "이더리움 devp2p ForkID(EIP-2124·EIP-6122) 구조, 교차 검증 규칙 및 go-ethereum 구현 분석"
tags: ["Network", "Research", "Ethereum", "devp2p"]
sample: false
---

## 0. 들어가며

**EIP**(Ethereum Improvement Proposal)는 이더리움을 개발하는 참여자들이 프로토콜을 발전시키면서 함께 정한 일종의 기술 합의서입니다. 이 문서들은 다루는 영역에 따라 크게 몇 가지 분류(Core, Networking, Interface, ERC 등)로 나뉘며, 각 분류는 해당 문서가 이더리움의 무엇을 다루는지 나타냅니다.

개인적으로 방대한 이더리움 구조 가운데서도 노드 간 통신을 책임지는 **네트워크 기술**에 특히 흥미를 느껴, 이번 시리즈에서는 네트워크 관련 EIP 문서를 중심으로 리뷰를 진행해 보고자 합니다.

---

## 1. 개요

이더리움 표준(EIP)이라고 하면 흔히 토큰 표준(ERC-20, ERC-721)이나 지갑 서명 방식을 먼저 떠올립니다. 하지만 이더리움은 중앙 서버 없이 전 세계 수천 개의 노드가 서로 직접 연결되어 블록과 트랜잭션을 주고받는 거대한 **P2P(Peer-to-Peer) 네트워크** 위에서 동작합니다.

그중에서도 이번 EIP 분석 시리즈는 패킷 구조와 프로토콜 설계 관점에서 **이더리움 실행 레이어의 P2P 네트워크 프로토콜(`devp2p`)**을 중심으로 정리합니다. 블록체인·노드 연결 기초를 정리한 0편을 바탕으로, 노드가 네트워크에 처음 합류해 데이터를 주고받는 실제 순서를 따라 3편으로 구성했습니다.

| 순서 | 대상 EIP / 주제 | 네트워크 단계 | 핵심 질문 |
| :--- | :--- | :--- | :--- |
| **[0편 (입문)]({{ '/writing/ethereum-p2p-basics/' | relative_url }})** | **노드 연결 · 하드포크 기초** | 사전 개념 | 이더리움 노드는 어떻게 연결되며, 왜 업그레이드 이력을 비교할까요? |
| **1편 (현재 글)** | **EIP-2124, EIP-6122** | 노드 탐색 · 핸드셰이크 | 수많은 피어 중 나와 같은 체인을 쓰는 노드를 어떻게 빠르게 구분할까요? |
| **[2편]({{ '/writing/ethereum-tx-announcement/' | relative_url }})** | **EIP-5793 (`eth/68`)** | 트랜잭션 전파 | 대용량 트랜잭션이 쏟아질 때 대역폭 낭비와 DoS를 어떻게 막을까요? |
| **[3편]({{ '/writing/ethereum-history-expiry/' | relative_url }})** | **EIP-7642 (`eth/69`)** | 블록 동기화 · 데이터 경량화 | 과거 데이터가 커질 때 동기화 트래픽을 어떻게 줄일까요? |

그 첫 번째로, 이더리움 노드들이 서로 처음 만났을 때 체인 호환성을 확인하는 식별자 **ForkID(EIP-2124)**와 PoS 전환 이후 확장된 **타임스탬프 규칙(EIP-6122)**을 살펴봅니다.

### 먼저 알아둘 용어

이더리움 네트워크 구조를 처음 접한다면 아래 5가지 개념만 먼저 짚고 넘어가면 됩니다.

| 용어 | 쉬운 설명 |
| :--- | :--- |
| **피어(Peer) / 핸드셰이크** | P2P 네트워크에 참여하는 개별 노드를 피어라 하며, 두 노드가 데이터를 주고받기 전 서로의 상태를 확인하는 첫인사 과정을 핸드셰이크(`Status`)라고 합니다. |
| **제네시스 블록(Genesis Block)** | 블록체인의 가장 첫 번째(0번) 블록입니다. 같은 네트워크에서 출발한 체인이라면 제네시스 블록 해시가 같습니다. |
| **하드포크(Hard Fork)** | 프로토콜 규칙을 바꾸는 대규모 업그레이드입니다. 업그레이드를 적용한 노드와 적용하지 않은 노드는 서로 다른 체인으로 갈라집니다. |
| **ENR (Ethereum Node Record)** | 노드의 IP, 포트, 체인 정보 등을 300바이트 이내로 담아두는 네트워크 명함(EIP-778)입니다. |
| **RLP / CRC32** | RLP는 이더리움에서 데이터를 바이트열로 직렬화하는 기본 인코딩 방식이며, CRC32는 데이터 변화를 4바이트 숫자로 압축해 확인하는 가벼운 체크섬 알고리즘입니다. |

---

## 2. 등장 배경

초기 이더리움 노드(`eth/63` 이하)는 피어와 연결할 때 `NetworkID`(네트워크 번호)와 `GenesisHash`(0번 블록 해시) 두 가지만 비교했습니다. 책으로 비유하면 **첫 페이지만 보고 같은 책인지 판단하는 방식**이었습니다.

하드포크가 거듭되면서 이 방식은 세 가지 한계를 드러냈습니다.

| 문제 상황 | 기존 방식의 한계 | 발생하는 자원 낭비 |
| :--- | :--- | :--- |
| **동일 제네시스 분기** | ETH와 ETC는 0번 블록이 같아 핸드셰이크를 그대로 통과함 | 이후 블록 헤더를 주고받아 검증에 실패한 뒤에야 연결 종료 |
| **구버전(Stale) 노드 잔존** | 업그레이드를 누락한 노드를 접속 시점에 구별할 수 없음 | 호환되지 않는 노드가 피어 슬롯을 점유하고 무효 데이터를 계속 요청 |
| **UDP 탐색 단계 식별 불가** | TCP 연결 전(Node Discovery)에는 상대 체인 정보를 알 수 없음 | 비호환 노드에 대해서도 매번 TCP 연결과 암호화 핸드셰이크 수행 |

**EIP-2124**는 이 문제를 해결하기 위해 노드 명함(ENR, 최대 300바이트)에 들어갈 만큼 짧은 요약 식별자 **ForkID**를 도입했습니다.

---

## 3. ForkID 구조와 계산

ForkID는 **"지금까지 어떤 업그레이드를 거쳤는지"**와 **"다음 업그레이드는 언제인지"**를 단 두 개의 값으로 압축해 표현합니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/ethereum-forkid/forkid-architecture.jpg' | relative_url }}"
       alt="ForkID 생성 구조(CRC32 누적) 및 P2P 2단계 필터링(UDP Discovery ENR, TCP Handshake Status) 흐름도"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 1] ForkID 생성 구조 및 P2P 2단계 필터링 도식
  </figcaption>
</figure>

### 포맷

ForkID는 두 필드를 RLP로 인코딩한 튜플입니다.

```text
ForkID = RLP([FORK_HASH, FORK_NEXT])
```

| 필드 | 타입 / 크기 | 역할 |
| :--- | :--- | :--- |
| **`FORK_HASH`** | `[4]byte` | 제네시스 해시와 **이미 통과한 포크 시점**을 누적 계산한 4바이트 IEEE CRC32 체크섬 |
| **`FORK_NEXT`** | `uint64` (최대 8바이트) | **예정된 다음 포크**의 블록 번호 또는 타임스탬프. 예정된 포크가 없으면 `0` |

### 계산 규칙

1. **초기값:** 32바이트 제네시스 블록 해시의 IEEE CRC32 값으로 시작합니다.
2. **오름차순 누적:** 이미 통과한 포크 시점을 **Big-Endian `uint64`(8바이트)**로 변환해 작은 값부터 차례로 CRC32에 누적 반영합니다.
3. **중복 제거:** 같은 블록 번호나 같은 타임스탬프에 여러 포크가 함께 적용되면 체크섬에는 한 번만 반영합니다.
4. **제네시스 포크 제외:** 테스트넷처럼 0번 블록부터 이미 특정 포크가 켜진 상태로 시작한다면 그 포크는 입력에서 뺍니다.

### 보안 해시(Keccak-256) 대신 CRC32를 선택한 이유

이더리움은 보통 32바이트짜리 암호학적 해시(`Keccak-256`)를 쓰지만, ForkID에는 4바이트 `CRC32`를 선택했습니다.

* **패킷 경량화:** ForkID는 UDP 기반 노드 탐색 레코드(ENR, 최대 300바이트)에도 실려야 하므로 크기가 작을수록 유리합니다.
* **역할 분리:** ForkID의 목적은 악의적 위조 방지가 아니라 우연한 체인 불일치 차단입니다. 공격자가 ForkID를 속여 연결하더라도 실제 블록·상태 검증 단계에서 어차피 걸러집니다.

### 메인넷 검산

메인넷 제네시스 해시부터 Homestead, DAO Fork까지의 `FORK_HASH`는 Python 표준 라이브러리만으로 직접 계산해 볼 수 있습니다.

```python
import struct
import zlib

# 이더리움 메인넷 제네시스 블록 해시
genesis_hash = bytes.fromhex(
    "d4e56740f876aef8c010b86a40d5f56745a118d0906a34e69aec8c0db1cb8fa3"
)

def update_crc(crc: int, value: int) -> int:
    # uint64 big-endian(8바이트) 인코딩 후 누적 IEEE CRC32 계산
    return zlib.crc32(struct.pack(">Q", value), crc) & 0xFFFFFFFF

h0 = zlib.crc32(genesis_hash) & 0xFFFFFFFF
h1 = update_crc(h0, 1_150_000)  # Homestead (블록 1,150,000)
h2 = update_crc(h1, 1_920_000)  # DAO Fork  (블록 1,920,000)

print(f"Genesis:   0x{h0:08x}")  # 0xfc64ec04
print(f"Homestead: 0x{h1:08x}")  # 0x97c2c34c
print(f"DAO Fork:  0x{h2:08x}")  # 0x91d1f948
```

---

## 4. EIP-6122: 타임스탬프 확장

### 전환 배경

2022년 The Merge로 이더리움이 지분증명(PoS)으로 전환되면서 합의 레이어는 12초 고정 슬롯을 기준으로 움직이게 되었습니다. 블록이 간혹 비는(missed slot) 상황에서도 실행 레이어와 합의 레이어가 정확히 같은 시각에 업그레이드되려면, 블록 번호 대신 **Unix 타임스탬프**를 기준으로 포크를 예약해야 했습니다.

2023년 4월 Shanghai 업그레이드부터 타임스탬프 기반 포크가 적용되면서, 기존 EIP-2124를 확장한 **EIP-6122**가 도입되었습니다.

### 추가 규칙

와이어 포맷(`RLP([FORK_HASH, FORK_NEXT])`)은 그대로 유지하면서 계산·검증 순서만 명확히 규정했습니다.

* **스케줄링 순서:** 타임스탬프 기반 포크는 반드시 모든 블록 번호 기반 포크 뒤에 배치합니다.
* **검증 순회 순서:** 검증 시 블록 번호 포크를 먼저 확인한 뒤 타임스탬프 포크를 확인합니다.
* **별도 구분 플래그 없음:** `FORK_NEXT`가 블록 번호인지 타임스탬프인지 별도 비트로 표시하지 않습니다. 순회 순서로 자연스럽게 구분되며, Unix 타임스탬프(16억 이상)와 메인넷 블록 번호(수천만 단위)는 값의 범위도 겹치지 않습니다.
* **자동 단절:** 타임스탬프 포크가 발동하는 순간, EIP-6122를 반영하지 않은 구버전 노드는 자연스럽게 연결이 끊깁니다.

### 메인넷 변천사

`go-ethereum`의 메인넷 테스트 벡터(`core/forkid/forkid_test.go`)에서 확인한 실제 `FORK_HASH` 변천사입니다.

| 포크 | 기준 (블록 / 타임스탬프) | `FORK_HASH` | 당시 `FORK_NEXT` | 비고 |
| :--- | :--- | :--- | :--- | :--- |
| **Genesis** | Block `0` | `0xfc64ec04` | `1150000` | `CRC32(genesisHash)` |
| **Homestead** | Block `1,150,000` | `0x97c2c34c` | `1920000` | 최초 블록 기반 포크 |
| **DAO Fork** | Block `1,920,000` | `0x91d1f948` | `2463000` | ETH·ETC 분기점 |
| **Shanghai** | Time `1681338455` | `0xdce96c2d` | `1710338135` | EIP-6122 최초 적용 |
| **Cancun** | Time `1710338135` | `0x9f3d2254` | `1746612311` | EIP-4844 Blob 도입 |
| **Prague** | Time `1746612311` | `0xc376cf8b` | `1764798551` | Pectra 업그레이드 |
| **Osaka** | Time `1764798551` | `0x5167e2a6` | `1765290071` | 다음 값 `1765290071`은 BPO1 포크 |

---

## 5. 교차 검증 규칙

언뜻 보면 두 노드의 `ForkID`가 완전히 같을 때(`==`)만 연결하면 될 것 같습니다. 하지만 실제 P2P 네트워크에서는 단순 일치 비교를 쓰면 정상 노드까지 끊겨 버립니다.

* **동기화 중인 노드:** 갓 실행된 노드는 과거 블록부터 차례로 내려받는 중이므로 아직 최신 포크에 도달하지 못해 `FORK_HASH`가 최신 노드와 다릅니다.
* **업그레이드 직전 기간:** 하드포크 예정일이 발표된 뒤 실제 적용 시점 전까지는, 미리 업데이트한 노드와 아직 업데이트하지 않은 노드가 같은 체인 위에서 정상 통신해야 합니다.

또한 A 노드는 연결을 허용했는데 B 노드는 거부하면 무한 재접속이 발생하므로, **양쪽 노드가 항상 같은 결론에 도달하도록** 대칭적인 4단계 규칙을 둡니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/ethereum-forkid/forkid-validation-flow.jpg' | relative_url }}"
       alt="원격 ForkID 수신 후 FORK_HASH 비교와 Rule 1a~4 판정으로 이어지는 교차 검증 흐름도"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 2] ForkID 교차 검증 흐름 도식
  </figcaption>
</figure>

| 규칙 | 조건 | 판정 | 네트워크 상황 |
| :--- | :--- | :--- | :--- |
| **Rule 1a** | `FORK_HASH` 일치 + 원격 `FORK_NEXT`가 0이 아님 + 로컬 head가 이미 원격 `FORK_NEXT` 이상 | **거부** | 원격이 예정한 포크 시점을 로컬은 포크 없이 지나감 (다른 미래 포크) |
| **Rule 1b** | `FORK_HASH` 일치 + 원격 `FORK_NEXT`가 0이거나 로컬 head가 원격 `FORK_NEXT` 미만 | **허용** | 현재 동일 상태. 미래 포크 인지 여부가 달라도 아직 도래 전이므로 유지 |
| **Rule 2 (Subset)** | 원격 `FORK_HASH`가 로컬 과거 체크섬의 부분집합 + 원격 `FORK_NEXT`가 로컬의 그 직후 포크 시점과 일치 | **허용** | 원격이 동기화 중이며, 다음 목표 포크가 로컬과 일치 |
| **Rule 3 (Superset)** | 원격 `FORK_HASH`가 로컬 과거 체크섬에 로컬이 아는 미래 포크를 순서대로 덧붙인 상위집합 | **허용** | 로컬이 동기화 중이며, 원격이 정상 업그레이드 경로 위에 있음 |
| **Rule 4 (Default)** | 위 1~3번에 해당하지 않는 모든 경우 | **거부** | 제네시스 불일치, 과거 포크 분기(ETH vs ETC), 구버전(Stale) 노드 |

### 상황별 검증 예시

포크 `A` 이후에 포크 `B`가 존재한다고 가정해 보겠습니다.

* **구버전(Stale) 노드 차단:** 로컬은 `A`, `B`를 모두 지났는데, 원격은 `A`만 알고 `B`를 모릅니다(`FORK_HASH = hash(A)`, `FORK_NEXT = 0`). 원격의 해시는 로컬의 과거 기록(부분집합)에 포함되지만, `FORK_NEXT`가 `0`으로 로컬의 다음 포크 `B`와 다릅니다. 따라서 Rule 2에서 탈락하고 Rule 4로 차단됩니다.
* **포크 도래 전 공존:** 로컬은 `A`를 지났고 다가올 `B`를 알고 있으며(`FORK_NEXT = B`), 원격은 `A`만 압니다(`FORK_NEXT = 0`). 아직 체인이 `B` 시점에 도달하지 않았으므로 두 노드의 `FORK_HASH`가 같고 Rule 1b로 정상 통신합니다.
* **다른 미래 포크 감지:** 로컬은 `A`만 적용한 채 시점 `B`를 포크 없이 통과했는데, 원격은 `A` 상태이면서 `FORK_NEXT = B`를 보냅니다. 로컬이 이미 `B`를 넘겼으므로 두 노드는 `B` 시점에서 다른 길로 갈라질 수밖에 없어 Rule 1a로 즉시 차단합니다.

---

## 6. go-ethereum 구현

네트워크 EIP는 온체인 스마트 컨트랙트가 아니라 이더리움 실행 클라이언트 코드와 메인넷 P2P 트래픽에 직접 구현됩니다. 가장 널리 쓰이는 클라이언트인 `go-ethereum`의 구현 구조는 다음과 같습니다.

### 주요 파일

| 파일 | 역할 |
| :--- | :--- |
| **`core/forkid/forkid.go`** | `ID` 구조체, 포크 수집(`gatherForks`), 생성(`NewID`), 검증 필터(`NewFilter`, `newFilter`) |
| **`core/forkid/forkid_test.go`** | 메인넷 포크별 `FORK_HASH` 테스트 벡터 및 Rule 1a~4 검증 매트릭스 |
| **`eth/protocols/eth/handshake.go`** | TCP 핸드셰이크(`Status`) 수신 시 원격 `ForkID`를 `forkFilter`로 검증 |
| **`eth/enr_entry.go`** | ENR(EIP-778)의 `eth` 필드에 `ForkID`를 기록·갱신해 UDP 탐색 단계 피어 선별에 활용 |

### 구현 포인트

1. **블록·타임스탬프 순회 분리 (`gatherForks`, `NewID`):**<br>
   `params.ChainConfig`에서 블록 번호 포크와 타임스탬프 포크를 따로 추출해 각각 정렬·중복 제거하고 `0` 시점 포크를 제외합니다. 체크섬을 계산할 때 블록 포크를 `head` 블록 번호와 먼저 비교하고, 모두 통과한 뒤 타임스탬프 포크를 블록 시간과 비교해 EIP-6122 순회 규칙을 코드 수준에서 강제합니다.

2. **원인별 에러 분리:**<br>
   `core/forkid/forkid.go`의 검증 필터는 연결 거부 원인을 두 가지 에러로 구분합니다.

   * `ErrRemoteStale` (`"remote needs update"`): 원격 노드가 과거 포크에 머물러 있거나 이미 지난 `FORK_NEXT`를 보낸 경우
   * `ErrLocalIncompatibleOrStale` (`"local incompatible or needs update"`): Rule 1a 위반이거나 로컬이 인지한 미래 포크 목록(Rule 3)에도 없는 미지의 체크섬인 경우

   노드 운영자는 로그에 찍힌 에러만 보고도 상대 노드가 구버전인지, 내 노드의 클라이언트나 설정이 잘못되었는지 즉시 구분할 수 있습니다.

3. **`eth_config` 확장 (EIP-7910):**<br>
   하드포크 전 노드 준비 상태를 자동 점검하는 `eth_config` JSON-RPC 응답의 `forkId` 필드에도 EIP-6122 형식의 4바이트 `FORK_HASH`가 그대로 노출됩니다.

---

## 7. 정리

EIP-2124와 EIP-6122는 4바이트 체크섬과 8바이트 예정 시점만으로 UDP 탐색(ENR)과 TCP 핸드셰이크 단계에서 비호환 피어를 조기에 걸러냅니다. 그러면서도 동기화 중인 노드와 아직 도래하지 않은 포크 노드의 연결은 끊지 않는 정교한 균형을 맞췄습니다.

다만 CRC32는 암호학적 인증이 아니므로 악의적인 노드의 위조 자체를 막지는 못합니다. ForkID는 합의·실행 검증을 대체하는 보안 장치가 아니라, 정상적인 설정 불일치와 구버전 노드로 인한 네트워크 자원 낭비를 진입점에서 줄이는 **조기 필터링 계층**으로 이해하는 것이 정확합니다.

다음 글에서는 이렇게 연결된 피어들 사이에서 **트랜잭션을 전파할 때 발생하는 대역폭 낭비와 DoS 문제**를 해결한 **[EIP-5793(`eth/68`)]({{ '/writing/ethereum-tx-announcement/' | relative_url }})**을 분석하겠습니다.

---

## 참고 자료

* [EIP-2124: Fork identifier for chain compatibility checks](https://eips.ethereum.org/EIPS/eip-2124)
* [EIP-6122: Forkid checks based on timestamps](https://eips.ethereum.org/EIPS/eip-6122)
* [EIP-7910: eth_config JSON-RPC Method](https://eips.ethereum.org/EIPS/eip-7910)
* [go-ethereum `core/forkid`](https://github.com/ethereum/go-ethereum/tree/master/core/forkid)
