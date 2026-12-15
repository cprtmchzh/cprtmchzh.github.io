---
title: "EIP-5793 (eth/68): 트랜잭션 공지와 대역폭 최적화"
date: 2026-12-15 16:00:00 +0900
category_slug: technical-writing
description: "이더리움 devp2p 트랜잭션 공지(EIP-5793·eth/68) 패킷 변화, 선별 수신, DoS 완화 및 go-ethereum 구현 분석"
tags: ["Network", "Research", "Ethereum", "devp2p"]
sample: false
---

## 1. 개요

[1편: EIP-2124 & EIP-6122 ForkID]({{ '/writing/ethereum-forkid/' | relative_url }})에서는 이더리움 노드가 피어 탐색(ENR)과 핸드셰이크(`Status`) 단계에서 나와 같은 체인을 쓰는 피어만 빠르게 선별하는 과정을 살펴보았습니다. 호환되는 피어와 연결을 맺고 나면, 실행 클라이언트(`devp2p`)가 가장 활발하게 주고받는 데이터는 아직 블록에 담기지 않은 **트랜잭션**입니다.

| 순서 | 대상 EIP / 주제 | 네트워크 단계 | 핵심 질문 |
| :--- | :--- | :--- | :--- |
| **[0편 (입문)]({{ '/writing/ethereum-p2p-basics/' | relative_url }})** | **노드 연결 · 하드포크 기초** | 사전 개념 | 이더리움 노드는 어떻게 연결되며, 왜 업그레이드 이력을 비교할까요? |
| **[1편]({{ '/writing/ethereum-forkid/' | relative_url }})** | **EIP-2124, EIP-6122** | 노드 탐색 · 핸드셰이크 | 수많은 피어 중 나와 같은 체인을 쓰는 노드를 어떻게 빠르게 구분할까요? |
| **2편 (현재 글)** | **EIP-5793 (`eth/68`)** | 트랜잭션 전파 | 대용량 트랜잭션이 쏟아질 때 대역폭 낭비와 DoS를 어떻게 막을까요? |
| **[3편]({{ '/writing/ethereum-history-expiry/' | relative_url }})** | **EIP-7642 (`eth/69`)** | 블록 동기화 · 데이터 경량화 | 과거 데이터가 커질 때 동기화 트래픽을 어떻게 줄일까요? |

이번 글에서는 트랜잭션 전파 단계에서 대용량 페이로드로 인한 대역폭 낭비와 DoS 증폭 문제를 완화하기 위해 도입된 **EIP-5793(`eth/68`)**을 분석합니다.

### 기초 용어

트랜잭션 전파 구조를 처음 접한다면 아래 5가지 개념을 먼저 짚고 넘어가면 됩니다.

| 용어 | 설명 |
| :--- | :--- |
| **멤풀 (Mempool)** | 사용자가 보낸 뒤 아직 블록에 포함되지 않은 대기 트랜잭션을 각 노드가 임시로 보관하는 공간입니다. |
| **브로드캐스트 vs 해시 공지** | 브로드캐스트(`Transactions`, `0x02`)는 트랜잭션 본문 전체를 곧바로 밀어 넣는 방식이고, 해시 공지(`NewPooledTransactionHashes`, `0x08`)는 식별자(해시)만 먼저 알린 뒤 없는 노드만 본문을 요청하게 하는 방식입니다. |
| **트랜잭션 타입 (EIP-2718)** | 트랜잭션 종류를 구분하는 1바이트 식별자입니다. 대표적으로 Legacy(`0x00`), AccessList(`0x01`), EIP-1559(`0x02`), Blob(`0x03`)이 있습니다. |
| **Blob 트랜잭션 (EIP-4844)** | 롤업(L2) 데이터를 저렴하게 싣기 위해 도입된 `Type 3` 트랜잭션입니다. Blob 1개당 약 128KB에 달해 일반 트랜잭션(수백 바이트)보다 수백 배 큽니다. |
| **DoS 증폭 (Amplification)** | 공격자가 아주 작은 요청·공지 패킷만 보내고도 피해 노드가 훨씬 큰 트래픽이나 연산을 처리하도록 유도해 자원을 고갈시키는 공격 양상입니다. |

---

## 2. 등장 배경

이더리움 실행 클라이언트는 모든 피어에게 트랜잭션 본문을 중복 전송하지 않기 위해, 일부 피어에게만 본문을 직접 보내고 나머지 피어에게는 해시만 먼저 알리는 **공지-요청(Announce-Fetch)** 패턴을 사용합니다.

```text
송신 피어                                      수신 노드
   │                                              │
   ├── 1. NewPooledTransactionHashes (0x08) ─────▶│  "이 해시들 가지고 있음"
   │                                              │  (내 멤풀에 없는 해시 확인)
   │◀─ 2. GetPooledTransactions (0x09) ───────────┤  "없는 것들 본문 요청"
   │                                              │
   ├── 3. PooledTransactions (0x0a) ─────────────▶│  트랜잭션 본문 전달
```

문제는 기존 **`eth/67`**의 `NewPooledTransactionHashes (0x08)` 패킷이 **32바이트 해시 목록만** 담고 있었다는 점입니다. 수신 노드 입장에서는 본문을 직접 받아 보기 전까지 그 해시가 250바이트짜리 일반 송금인지, 수백 KB짜리 대용량 트랜잭션인지 전혀 알 수 없었습니다.

### EIP-4844 도입과 대역폭·DoS 문제

이 한계는 [EIP-4844](https://eips.ethereum.org/EIPS/eip-4844)로 **Blob 트랜잭션(`Type 3`)**이 도입되면서 심각한 운영·보안 문제로 커졌습니다.

* **블라인드 요청에 따른 대역폭 점유:** Blob 1개는 128KB(131,072바이트)이며, 하나의 Blob 트랜잭션에는 여러 개의 Blob이 담길 수 있습니다. 수신 노드가 크기를 모른 채 해시 수십 개를 한꺼번에 요청하면 단 한 번의 응답으로 수 MB~수십 MB가 밀려들어 피어 간 TCP 연결이 장시간 점유됩니다.
* **DoS 증폭 위험:** 악의적인 피어가 32바이트 해시만 공지해도 수신 노드는 128KB 이상의 본문을 요청·검증해야 하므로, 공지 크기 대비 수신 트래픽이 수천 배로 증폭됩니다.
* **선택적 수신 불가:** 메모리나 대역폭이 빠듯한 노드, 혹은 특정 타입의 트랜잭션을 별도로 제한하고 싶은 노드라도 요청 단계에서 이를 걸러낼 수단이 없었습니다.

**EIP-5793(`eth/68`)**은 공지 패킷에 **트랜잭션 타입(`types`)**과 **크기(`sizes`)**를 함께 실어, 수신 노드가 본문을 요청하기 전에 선별과 속도 제어를 수행할 수 있도록 설계되었습니다.

---

## 3. 패킷 변화

`eth/68`에서 바뀐 것은 오직 `NewPooledTransactionHashes (0x08)` 패킷의 페이로드 구조입니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/ethereum-tx-announcement/eth68-packet-comparison.jpg' | relative_url }}"
       alt="eth/67 해시 단독 전달 패킷과 eth/68 타입·크기·해시 병렬 전달 패킷 구조 비교 도식"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 1] eth/67과 eth/68의 NewPooledTransactionHashes(0x08) 패킷 구조 비교 도식
  </figcaption>
</figure>

### 포맷 비교

```text
eth/67: [hash_0: B_32, hash_1: B_32, ...]
eth/68: [types: B, [size_0: P, size_1: P, ...], [hash_0: B_32, hash_1: B_32, ...]]
```

| 항목 | `eth/67` | `eth/68` (EIP-5793) |
| :--- | :--- | :--- |
| **패킷 코드** | `0x08` (`NewPooledTransactionHashes`) | `0x08` (`NewPooledTransactionHashes`) |
| **전달 요소** | 해시 리스트 1개 | `types`, `sizes`, `hashes` 3개 병렬 구조 |
| **`types` 인코딩** | 없음 | **바이트 배열(`B`)**, 인덱스당 1바이트 (EIP-2718 타입) |
| **`sizes` 인코딩** | 없음 | 양의 정수 리스트(`[P, ...]`), RLP 인코딩 바이트 크기 |
| **`hashes` 인코딩** | 32바이트 해시 리스트(`[B_32, ...]`) | 32바이트 해시 리스트(`[B_32, ...]`) |
| **권장 공지 상한** | 패킷당 최대 4,096건 | 패킷당 최대 4,096건 (세 배열 길이 일치 필수) |

같은 인덱스 `i`에 놓인 `types[i]`, `sizes[i]`, `hashes[i]`가 하나의 트랜잭션을 가리킵니다. 예를 들어 `types = 0x0203`, `sizes = [250, 131072]`, `hashes = [hash_0, hash_1]`이라면 0번은 250바이트 EIP-1559 트랜잭션, 1번은 128KB Blob 트랜잭션임을 본문 요청 전에 알 수 있습니다.

### `types`가 바이트 배열(`B`)로 표준화된 배경

RLP 인코딩 관례만 보면 `sizes`나 `hashes`처럼 `types`도 `[type_0, type_1, ...]` 형태의 리스트로 정의하는 편이 자연스럽습니다. 실제로 EIP-5793을 보면 `sizes`와 `hashes`는 리스트인데 `types`만 **바이트 배열(`B`)**로 되어 있습니다.

여기에는 실무적인 비하인드가 있습니다. [EIP-5793의 Rationale 절](https://eips.ethereum.org/EIPS/eip-5793#rationale)에 따르면, **초기 클라이언트 구현들이 실수로 `types`를 RLP 리스트가 아닌 바이트 배열로 구현**해 버렸습니다. 뒤늦게 차이를 확인했을 때 이미 여러 클라이언트 팀이 해당 형식으로 구현과 테스트를 맞춘 상태였기 때문에, 불필요한 재작업과 호환성 혼선을 줄이기 위해 **초기 구현의 바이트 배열 형식을 그대로 표준으로 채택**했습니다.

결과적으로는 타입 값이 1바이트 정수(`0x00`~`0x7f`)이므로 바이트 배열로 묶었을 때 별도 리스트 원소 구분 없이 정확히 건당 1바이트로 압축되는 부수적인 이점도 얻었습니다.

---

## 4. 동작 원리와 트레이드오프

`types`와 `sizes`를 미리 알게 된 수신 노드는 단순히 "없는 해시는 전부 요청"하던 방식에서 벗어나, **선별 요청(Selective Fetch)**과 **피어 스로틀링(Throttling)**을 적용할 수 있습니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/ethereum-tx-announcement/eth68-selective-fetch-flow.jpg' | relative_url }}"
       alt="원격 피어 공지 수신 후 구조 검증, 타입·크기 기반 배치 할당과 스로틀링, 수신 본문 대조 및 악성 피어 차단으로 이어지는 흐름도"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 2] eth/68 타입·크기 기반 선별 수신 및 악성 공지 검증 흐름 도식
  </figcaption>
</figure>

### 선별 요청과 스로틀링 시나리오

한 피어가 아래와 같이 4건의 트랜잭션을 공지했다고 가정해 보겠습니다.

| 인덱스 | `type` | `size` | 의미 |
| :--- | :--- | :--- | :--- |
| `0` | `0x02` | `240` | 일반 EIP-1559 송금 |
| `1` | `0x02` | `680` | 일반 스마트 컨트랙트 호출 |
| `2` | `0x03` | `131,500` | Blob 1개가 포함된 대용량 트랜잭션 |
| `3` | `0x03` | `262,800` | Blob 2개가 포함된 대용량 트랜잭션 |

수신 노드는 한 번의 `GetPooledTransactions (0x09)` 요청 배치에 실을 **최대 건수(예: 256건)**와 **최대 총 크기(예: 128KB)**를 기준으로 요청을 쪼갭니다.

1. 인덱스 `0`, `1`은 합쳐도 920바이트에 불과하므로 한 배치로 묶어 즉시 요청합니다.
2. 인덱스 `2`는 단독으로도 128KB를 넘기므로, 다른 Blob 트랜잭션(`3`)과 합치지 않고 **한 번에 1건씩만** 분리해 요청합니다.
3. 특정 피어가 대용량 Blob 공지만 반복적으로 쏟아내면, 대기열 할당과 동시 요청 수를 제한해 다른 정상 피어의 일반 트랜잭션 전파가 밀리지 않도록 스로틀링합니다.

### 허위 공지 방어

공지 단계의 `type`과 `size`는 송신 피어가 일방적으로 선언하는 메타데이터입니다. 악의적인 피어가 256KB Blob 트랜잭션을 `type=0x02`, `size=200`으로 속여 공지한 뒤 대량 요청을 유도할 수도 있습니다. 클라이언트는 이를 다단계로 방어합니다.

* **1차 구조·한도 검증:** `len(types) == len(sizes) == len(hashes)`가 맞지 않으면 잘못된 패킷(Malformed Packet)으로 즉시 거부하고, 피어당 대기 공지 상한(4,096건)을 넘기는 스팸은 버립니다.
* **2차 크기 기반 스케줄링 제한:** 공지된 `size` 기준으로 배치 크기 상한(128KB)과 건수 상한(256건)을 걸어 단일 요청의 폭발을 막습니다.
* **3차 실제 본문 대조 및 피어 차단:** 실제 `PooledTransactions (0x0a)` 본문이 도착하면, 실제 `tx.Type`과 `tx.Size`를 앞서 피어가 공지한 메타데이터와 대조합니다. 타입이 다르거나 크기가 허용 오차(예: `go-ethereum` 기준 8바이트)를 넘어 어긋나면 프로토콜 위반으로 간주하고 해당 피어의 연결을 즉시 끊습니다.

### 트레이드오프

EIP-5793은 공짜 최적화가 아니라 명확한 트레이드오프를 전제로 합니다.

| 관점 | 변화 | 평가 |
| :--- | :--- | :--- |
| **공지 패킷 크기 (비용)** | 건당 `type` 1B + `size` 1~4B 추가 (기존 32B 대비 약 6~15% 증가) | 4,096건 최대 공지 기준 약 10~20KB 수준 증가로 부담이 작음 |
| **본문 수신 트래픽 (이득)** | 대용량 Blob 트랜잭션의 블라인드 요청·중복 대역폭 점유 방지 | Blob 1건(128KB+)만 걸러내도 공지 오버헤드를 압도적으로 상쇄 |
| **구현 복잡도** | 공지 시 메타데이터 저장 및 수신 후 교차 검증 로직 추가 필요 | 악성 피어 탐지와 연결 품질 보호를 위한 필수 비용 |

---

## 5. go-ethereum 구현

메인넷 실행 클라이언트인 `go-ethereum`에서는 `eth/68` 패킷 정의와 `TxFetcher` 스케줄러에 EIP-5793 로직이 직접 반영되어 있습니다.

### 주요 파일

| 파일 | 역할 |
| :--- | :--- |
| **`eth/protocols/eth/protocol.go`** | `NewPooledTransactionHashesPacket` 구조체와 메시지 코드(`0x08`) 정의 |
| **`eth/protocols/eth/handler.go`** | 수신 패킷 라우팅(`handleNewPooledTransactionHashes`), 배열 길이 검증 및 `TxFetcher.Notify` 전달 |
| **`eth/fetcher/tx_fetcher.go`** | 공지 대기열 관리, `type`·`size` 기반 배치 할당, 수신 본문 메타데이터 대조 및 피어 차단 |

### 구현 포인트

1. **패킷 구조체 (`eth/protocols/eth/protocol.go`):**<br>
   EIP-5793의 바이트 배열 규칙을 그대로 반영해 `Types`를 `[]byte`로 선언합니다.

   ```go
   type NewPooledTransactionHashesPacket struct {
       Types  []byte
       Sizes  []uint32
       Hashes []common.Hash
   }
   ```

   수신 핸들러에서는 가장 먼저 `len(ann.Hashes) != len(ann.Types) || len(ann.Hashes) != len(ann.Sizes)` 여부를 검사해 길이가 어긋난 패킷을 차단합니다.

2. **배치 상한과 Blob 1건 제한 (`eth/fetcher/tx_fetcher.go`):**<br>
   `TxFetcher`는 피어당 공지·요청 한도를 상수로 제한합니다.

   * `maxTxAnnounces = 4096`: 피어당 추적하는 최대 대기 공지 수
   * `maxTxRetrievals = 256`: 한 번의 요청 배치에 담는 최대 트랜잭션 수
   * `maxTxRetrievalSize = 128 * 1024` (128KB): 한 배치에서 요청할 공지 크기 합계 상한

   특히 `maxTxRetrievalSize`를 **128KB**로 잡은 이유는 코드 주석에도 명시되어 있듯, 한 번의 요청에서 **최대 1건의 Blob 트랜잭션만 가져오도록 제한해 두 피어 사이의 연결이 대용량 데이터에 독점되는 현상을 막기 위해서**입니다.

3. **수신 후 메타데이터 검증과 8바이트 오차 허용 (`eth/fetcher/tx_fetcher.go`):**<br>
   `Notify(peer, types, sizes, hashes)`로 저장해 둔 공지 메타데이터(`meta.kind`, `meta.size`)는 실제 트랜잭션이 도착해 `cleanup` 경로를 탈 때 실물 트랜잭션과 비교됩니다.

   * `delivery.metas[i].kind != meta.kind`: 공지 타입 불일치 → `f.dropPeer(peer)` 호출로 즉시 연결 종료
   * `math.Abs(float64(size) - float64(meta.size)) > 8`: 공지 크기 불일치 → `f.dropPeer(peer)` 호출로 즉시 연결 종료

   크기 비교에 8바이트의 여유(wiggle room)를 두는 이유는 RLP 전송 포맷과 합의 포맷 사이의 미세한 직렬화 길이 차이로 정상 피어가 오탐 차단되는 일을 방지하기 위함입니다.

---

## 6. 정리

EIP-5793(`eth/68`)은 `NewPooledTransactionHashes` 패킷에 `types`와 `sizes`를 추가하는 비교적 작은 변경만으로, EIP-4844 이후 급격히 커진 트랜잭션 전파 트래픽의 제어권을 수신 노드 쪽으로 되돌려 놓았습니다. 건당 몇 바이트의 공지 비용을 더 쓰는 대신 128KB 단위 Blob 트랜잭션의 블라인드 요청과 DoS 증폭을 막고, 허위 공지 피어를 본문 검증 단계에서 곧바로 걸러내는 구조를 만든 셈입니다.

다음 3편에서는 피어 연결(1편)과 트랜잭션 전파(2편)에 이어, 과거 블록 데이터가 끝없이 커지는 환경에서 **블록 동기화 트래픽을 줄이고 히스토리 만료에 대응하는 [EIP-7642(`eth/69`)]({{ '/writing/ethereum-history-expiry/' | relative_url }})**를 분석하겠습니다.

---

## 참고 자료

* [EIP-5793: eth/68 - Add tx type to tx announcement](https://eips.ethereum.org/EIPS/eip-5793)
* [EIP-4844: Shard Blob Transactions](https://eips.ethereum.org/EIPS/eip-4844)
* [devp2p: Ethereum Wire Protocol (`eth`)](https://github.com/ethereum/devp2p/blob/master/caps/eth.md)
* [go-ethereum `eth/protocols/eth/protocol.go`](https://github.com/ethereum/go-ethereum/blob/master/eth/protocols/eth/protocol.go)
* [go-ethereum `eth/fetcher/tx_fetcher.go`](https://github.com/ethereum/go-ethereum/blob/master/eth/fetcher/tx_fetcher.go)
