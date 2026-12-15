---
title: "EIP-7642 (eth/69): 블록 동기화 경량화와 히스토리 만료"
date: 2026-12-16 07:00:00 +0900
category_slug: technical-writing
description: "이더리움 eth/69(EIP-7642) Status·Receipts 경량화, BlockRangeUpdate 및 go-ethereum 구현 분석"
tags: ["Network", "Research", "Ethereum", "devp2p"]
sample: false
---

## 1. 개요

지금까지 이더리움 실행 레이어 P2P 네트워크(`devp2p`)에서 노드가 처음 만나 체인 호환성을 확인하는 단계([1편: ForkID]({{ '/writing/ethereum-forkid/' | relative_url }}))와, 연결된 피어 사이에서 대용량 트랜잭션 전파를 제어하는 단계([2편: EIP-5793 `eth/68`]({{ '/writing/ethereum-tx-announcement/' | relative_url }}))를 살펴보았습니다.

| 순서 | 대상 EIP / 주제 | 네트워크 단계 | 핵심 질문 |
| :--- | :--- | :--- | :--- |
| **[0편 (입문)]({{ '/writing/ethereum-p2p-basics/' | relative_url }})** | **노드 연결 · 하드포크 기초** | 사전 개념 | 이더리움 노드는 어떻게 연결되며, 왜 업그레이드 이력을 비교할까요? |
| **[1편]({{ '/writing/ethereum-forkid/' | relative_url }})** | **EIP-2124, EIP-6122** | 노드 탐색 · 핸드셰이크 | 수많은 피어 중 나와 같은 체인을 쓰는 노드를 어떻게 빠르게 구분할까요? |
| **[2편]({{ '/writing/ethereum-tx-announcement/' | relative_url }})** | **EIP-5793 (`eth/68`)** | 트랜잭션 전파 | 대용량 트랜잭션이 쏟아질 때 대역폭 낭비와 DoS를 어떻게 막을까요? |
| **3편 (현재 글)** | **EIP-7642 (`eth/69`)** | 블록 동기화 · 데이터 경량화 | 과거 데이터가 커질 때 동기화 트래픽을 어떻게 줄일까요? |

시리즈의 마지막인 이번 글에서는 블록체인의 과거 이력이 계속 누적되는 환경에서 **동기화 트래픽을 대폭 줄이고 과거 데이터 만료(History Expiry)에 대응하기 위해 도입된 EIP-7642(`eth/69`)**를 분석합니다.

### 기초 용어

블록 동기화와 히스토리 만료 구조를 이해하기 위해 아래 5가지 개념을 먼저 짚고 넘어가면 됩니다.

| 용어 | 설명 |
| :--- | :--- |
| **동기화 (Sync)** | 새 노드가 제네시스 또는 체크포인트부터 최신 블록까지의 헤더·바디·영수증·상태를 다른 피어에게서 내려받아 검증하는 과정입니다. |
| **Total Difficulty (`td`)** | 작업증명(PoW) 시절 체인의 누적 채굴 난이도입니다. 2022년 The Merge(PoS 전환) 이후 더 이상 증가하지 않는 고정값이 되었습니다. |
| **Receipt & Bloom Filter (256B)** | 영수증(Receipt)은 트랜잭션 실행 결과(성공 여부, 가스 사용량, 이벤트 로그)를 담은 기록이며, Bloom Filter는 로그를 빠르게 검색하기 위해 영수증마다 붙는 256바이트 비트맵입니다. |
| **History Expiry** | [EIP-4444](https://eips.ethereum.org/EIPS/eip-4444) 논의에서 출발한 개념으로, 노드가 아주 오래된 과거 블록(예: Pre-merge 구간)을 영구 보관하지 않고 만료·정리해 디스크 부담을 줄이는 정책입니다. |
| **Epoch (에포크)** | 이더리움 PoS 합의 레이어의 시간 단위로, 12초 슬롯 32개(최대 32블록, 약 6.4분)를 하나의 에포크로 묶습니다. |

---

## 2. 등장 배경

`eth/68`까지의 이더리움 와이어 프로토콜은 모든 풀 노드가 제네시스(0번 블록)부터 최신 블록까지 모든 과거 데이터를 영구히 보관한다는 전제 아래 설계되었습니다. 하지만 네트워크가 10년 가까이 운영되고 PoS 전환과 History Expiry가 현실화되면서 세 가지 구조적 병목이 드러났습니다.

### 무의미해진 `td` 필드 잔존

The Merge 이후 체인 선택은 합의 레이어의 PoS 규칙이 담당하며, 실행 레이어 핸드셰이크(`Status`)에 남아 있던 `td`(Total Difficulty)는 더 이상 변하지 않는 레거시 필드가 되었습니다. 그런데도 모든 피어 연결마다 불필요한 `td`를 계속 교환하고 처리해야 했습니다.

### 피어 보유 블록 범위 미파악

History Expiry가 적용되면 어떤 피어는 The Merge 이후 블록만 보유하고, 어떤 피어는 제네시스부터 전체 히스토리를 보유하는 혼재 환경이 됩니다. 기존 `Status` 메시지는 피어의 최신 블록 해시(`headHash`)만 알려줄 뿐 **어느 블록 높이부터 데이터를 서빙할 수 있는지**를 표현하지 못했습니다. 그 결과 동기화 노드가 과거 블록을 삭제한 피어에게 무작정 `GetBlockBodies`나 `GetReceipts`를 보냈다가 빈 응답·실패를 겪고 재시도하는 낭비가 반복되었습니다.

### 동기화 1회당 약 530GB의 Bloom Filter 낭비

가장 큰 트래픽 병목은 영수증(`Receipts`, `0x10`) 전송에 있었습니다.

* 대부분의 실행 클라이언트는 디스크 용량을 아끼기 위해 개별 트랜잭션 영수증의 **256바이트 Bloom Filter를 로컬 DB에 저장하지 않습니다**.
* 그런데 `eth/68` 프로토콜은 영수증 응답에 256바이트 `bloom` 필드를 포함하도록 규정했습니다.
* 결국 데이터를 제공하는 피어는 요청을 받을 때마다 **CPU로 Bloom Filter를 일일이 재생성해 네트워크로 전송**했고, 이를 받은 동기화 노드는 영수증 루트 검증에만 쓰고 곧바로 버렸습니다.
* [EIP-7642](https://eips.ethereum.org/EIPS/eip-7642) 추산에 따르면 누적 약 23억 건의 트랜잭션에 대해 256바이트씩 계산·전송하는 낭비가 **전체 동기화 1회당 약 530GB** 규모에 달합니다.

---

## 3. 패킷 변화

**EIP-7642(`eth/69`)**는 위 세 가지 병목을 한 번에 정리하기 위해 `Status`와 `Receipts` 포맷을 개편하고, 신규 메시지 `BlockRangeUpdate`를 추가했습니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/ethereum-history-expiry/eth69-protocol-comparison.jpg' | relative_url }}"
       alt="eth/68과 eth/69의 Status 핸드셰이크, Receipts 256B Bloom 제거, BlockRangeUpdate 신규 메시지 구조 비교 도식"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 1] eth/68과 eth/69(EIP-7642)의 핵심 메시지 및 Receipt 구조 비교 도식
  </figcaption>
</figure>

### `eth/68` vs `eth/69` 비교

| 메시지 (코드) | `eth/68` (기존) | `eth/69` (EIP-7642) | 핵심 개선 |
| :--- | :--- | :--- | :--- |
| **`Status` (`0x00`)** | `[version, networkid, td, headHash, genesis, forkid]` | `[version, networkid, genesis, forkid, earliestBlock, latestBlock, latestBlockHash]` | 무의미한 `td` 제거, 초기 서빙 블록 범위 명시 |
| **`Receipts` (`0x10`)** | 256B `bloom` 포함 + EIP-2718 타입 래핑 | `[tx-type, post-state-or-status, cumulative-gas, logs]` | 256B Bloom 전송 제거(약 530GB 절감) 및 플랫 구조화 |
| **`BlockRangeUpdate` (`0x11`)** | 없음 | `[earliestBlock, latestBlock, latestBlockHash]` | 실행 중 변동된 보유 블록 범위를 동적으로 통지 |

### `Status (0x00)` 개편

핸드셰이크 시점부터 `td`를 제거하고 세 필드를 추가했습니다.

* **`earliestBlock`:** 피어가 서빙할 수 있는 가장 오래된 블록 번호 (전체 히스토리 보유 시 `0`, Pre-merge 만료 시 The Merge 블록 번호 등)
* **`latestBlock`:** 피어가 보유한 최신 블록 번호
* **`latestBlockHash`:** `latestBlock`에 해당하는 32바이트 블록 해시

이제 동기화 노드는 핸드셰이크를 마치자마자 피어별 서빙 가능 구간을 메모리에 기록해 두고, 과거 블록 요청을 해당 구간을 실제로 보유한 피어에게만 보낼 수 있습니다.

### `Receipts (0x10)` 단순화

`eth/69`에서는 네트워크 전송용 영수증에서 256바이트 `bloom`을 완전히 빼고, EIP-2718 타입별 중첩 래핑 대신 단일 플랫 RLP 리스트로 통일했습니다.

```text
eth/69 receipt = [tx-type, post-state-or-status, cumulative-gas, logs]
```

* **`tx-type`:** 트랜잭션 타입(`0x00`, `0x01`, `0x02`, `0x03` 등)
* **`post-state-or-status`:** 구버전 상태 루트 또는 실행 성공·실패 코드(`1`/`0`)
* **`cumulative-gas`:** 해당 트랜잭션까지 블록 내 누적 가스 사용량
* **`logs`:** 트랜잭션 실행 중 발생한 이벤트 로그 배열

### `BlockRangeUpdate (0x11)` 신설과 동기화 흐름

노드는 시간이 지남에 따라 새 블록을 계속 동기화하거나 오래된 히스토리를 정리(프루닝)하므로, 핸드셰이크 때 알린 블록 범위가 바뀝니다. 이를 반영하기 위해 신설된 `BlockRangeUpdate (0x11)` 메시지는 피어가 자신의 최신 `[earliestBlock, latestBlock, latestBlockHash]`를 상대에게 알려주는 단방향 통지입니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/ethereum-history-expiry/eth69-block-range-sync.jpg' | relative_url }}"
       alt="History Expiry 피어와 전체 히스토리 피어가 Status와 BlockRangeUpdate로 보유 범위를 알리고, 동기화 노드가 범위 밖 피어를 제외해 경량 Receipts를 수신·검증하는 흐름도"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 2] History Expiry 환경에서의 BlockRangeUpdate 기반 동기화 흐름 도식
  </figcaption>
</figure>

---

## 4. 보안과 트레이드오프

EIP-7642는 대역폭을 크게 아끼는 대신 연산 위치 이동과 네트워크 제어 규칙을 함께 설계했습니다.

### 대역폭 절감과 수신 측 로컬 연산

| 관점 | 변화 | 트레이드오프 평가 |
| :--- | :--- | :--- |
| **송신 노드 부담** | 매 요청마다 수행하던 256B Bloom CPU 재생성·전송 제거 | 서빙 노드의 아웃바운드 대역폭(약 530GB/동기화)과 CPU 부하 대폭 감소 |
| **수신 노드 부담** | 블록 헤더의 `receiptsRoot` 검증 시 필요에 따라 로컬에서 Bloom 계산 | 수신 노드는 어차피 동기화 1회만 검증하면 되므로 전체 네트워크 기준 압도적 이득 |
| **와이어 포맷 일관성** | 합의용 영수증 포맷(Bloom 포함)과 전송용 포맷(Bloom 제외)이 분리됨 | 클라이언트 인코딩·디코딩 계층이 소폭 분기되지만 경량화 이점이 훨씬 큼 |

### `BlockRangeUpdate` 스팸 방지

새 블록이 12초마다 생성될 때마다 모든 피어에게 `BlockRangeUpdate`를 보내면 제어 패킷 트래픽이 불필요하게 늘어납니다. EIP-7642는 이를 막기 위해 **에포크(32블록, 약 6.4분)당 최대 1회**만 전송하도록 제한하고, 실제로 보유 범위에 의미 있는 변동이 있을 때만 알리도록 규정했습니다. 또한 수신 노드는 `earliestBlock > latestBlock` 같은 비정상 범위나 과도한 빈도의 업데이트를 검증해 오동작·악성 피어를 제어합니다.

### `eth/68`·`eth/69` 병행 운영 전략

네트워크 프로토콜 업그레이드는 합의 하드포크처럼 한 시각에 모든 노드를 강제 전환할 필요가 없습니다. 0편에서 살펴본 RLPx `Hello` 협상 단계에서 각 클라이언트가 `capabilities`로 `["eth/68", "eth/69"]`를 함께 광고하면, 두 노드 모두 `eth/69`를 지원할 때는 자동으로 상위 버전인 `eth/69`를 선택하고, 상대가 구버전이면 자연스럽게 `eth/68`로 폴백해 무중단 전환이 가능합니다.

---

## 5. 클라이언트 구현

EIP-7642(`eth/69`)는 2025년 말 **Fusaka** 업그레이드 전후로 `go-ethereum`(Geth), `reth`, `nethermind` 등 주요 메인넷 실행 클라이언트에 순차 도입되어, Pre-merge 히스토리 만료와 동기화 경량화의 기반 프로토콜로 동작하고 있습니다.

### `go-ethereum` 주요 파일

| 파일 | 역할 |
| :--- | :--- |
| **`eth/protocols/eth/protocol.go`** | `StatusPacket69`, `BlockRangeUpdatePacket`, `BlockRangeUpdateMsg (0x11)` 및 `eth/69` 영수증 코덱 정의 |
| **`eth/protocols/eth/handshake.go`** | `eth/69` 협상 시 `StatusPacket69` 교환 및 초기 보유 블록 범위 검증 |
| **`eth/protocols/eth/handler.go`** | `eth/69` 메시지 라우팅(`BlockRangeUpdate`, 경량 `Receipts` 처리 등) |
| **`eth/handler.go`** | `blockRangeState`로 체인 헤드·히스토리 변경 이벤트를 구독하고 에포크 주기에 맞춰 `BlockRangeUpdatePacket` 브로드캐스트 |

### 구현 포인트

1. **핸드셰이크 구조체 분리 (`StatusPacket69`):**<br>
   `eth/protocols/eth/protocol.go`에는 기존 `eth/68`용 상태 구조체와 별도로 `TD`가 빠지고 블록 범위가 들어간 `StatusPacket69`가 정의되어 있어 두 버전을 동시에 지원합니다.

   ```go
   type StatusPacket69 struct {
       ProtocolVersion uint32
       NetworkID       uint64
       Genesis         common.Hash
       ForkID          forkid.ID

       EarliestBlock   uint64
       LatestBlock     uint64
       LatestBlockHash common.Hash
   }
   ```

2. **동적 범위 통지 구조체 (`BlockRangeUpdatePacket`):**<br>
   초기 핸드셰이크 이후 범위가 변하면 아래 구조체를 `0x11` 메시지로 전송하며, `eth/handler.go`의 `blockRangeState`가 헤드 변경 및 `SetHead`·프루닝 이벤트를 감시해 에포크 제한을 지키며 업데이트를 송출합니다.

   ```go
   type BlockRangeUpdatePacket struct {
       EarliestBlock   uint64
       LatestBlock     uint64
       LatestBlockHash common.Hash
   }
   ```

3. **수신 측 영수증 재구성:**<br>
   `eth/69` 피어로부터 Bloom이 생략된 `Receipts`를 받으면, 수신 클라이언트가 헤더의 `receiptsRoot` 해시를 검증하는 시점에만 로컬에서 Bloom을 계산해 머클 패트리샤 트라이 검증을 완료한 뒤 디스크에는 원래처럼 경량 형태로 저장합니다.

---

## 6. 시리즈 정리

0편부터 3편까지 이더리움 실행 레이어 P2P 네트워크(`devp2p`)가 **노드 탐색 → 트랜잭션 전파 → 블록 동기화**로 이어지는 전 생애주기에서 어떤 병목을 만났고, EIP로 어떻게 해결했는지 따라가 보았습니다.

| 단계 | 대표 표준 | 해결한 핵심 병목 | 핵심 메커니즘 |
| :--- | :--- | :--- | :--- |
| **1. 노드 탐색 · 연결** | [EIP-2124, EIP-6122]({{ '/writing/ethereum-forkid/' | relative_url }}) | 동일 제네시스 분기(ETH/ETC), 구버전(Stale) 노드 점유 | 4B `FORK_HASH` + 8B `FORK_NEXT` 기반 2단계 조기 필터링 |
| **2. 트랜잭션 전파** | [EIP-5793 (`eth/68`)]({{ '/writing/ethereum-tx-announcement/' | relative_url }}) | 128KB+ Blob 트랜잭션 블라인드 요청과 DoS 증폭 | 공지 패킷에 `types`·`sizes` 포함, 128KB 배치 선별 수신 및 허위 공지 차단 |
| **3. 블록 동기화** | EIP-7642 (`eth/69`) | 무의미한 `td`, 530GB Bloom 낭비, History Expiry 요청 실패 | `td`·Bloom 제거, `Status` 및 `BlockRangeUpdate`로 서빙 범위 공지 |

세 편을 관통하는 설계 원칙은 하나로 모입니다. **무거운 데이터를 주고받기 전에 최소한의 메타데이터로 먼저 선별하고, 계산으로 복원할 수 있는 중복 데이터는 네트워크에 싣지 않는다**는 점입니다. 중앙 서버 없이 수천 대의 노드가 스스로 건강하게 유지되는 P2P 프로토콜 설계 감각을 익히는 데 이번 시리즈가 좋은 출발점이 되길 바랍니다.

---

## 참고 자료

* [EIP-7642: eth/69 - history expiry and simpler receipts](https://eips.ethereum.org/EIPS/eip-7642)
* [EIP-4444: Bound Historical Data in Execution Clients](https://eips.ethereum.org/EIPS/eip-4444)
* [devp2p: Ethereum Wire Protocol (`eth`)](https://github.com/ethereum/devp2p/blob/master/caps/eth.md)
* [go-ethereum `eth/protocols/eth/protocol.go`](https://github.com/ethereum/go-ethereum/blob/master/eth/protocols/eth/protocol.go)
* [go-ethereum `eth/protocols/eth/handshake.go`](https://github.com/ethereum/go-ethereum/blob/master/eth/protocols/eth/handshake.go)
* [go-ethereum `eth/protocols/eth/handler.go`](https://github.com/ethereum/go-ethereum/blob/master/eth/protocols/eth/handler.go)
