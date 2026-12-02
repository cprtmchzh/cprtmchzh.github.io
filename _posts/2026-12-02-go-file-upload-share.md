---
title: "GoLang으로 파일 업로드·공유 서비스 만들기"
date: 2026-12-02 00:00:00 +0900
category_slug: development
description: "HTML과 Go로 PNG 업로드·공유 서비스를 구현하고 Vercel에 배포했다. 무작위 파일명과 공유 ID, 비공개 Blob 저장 구조, 정부 가이드 기반 보안 조치와 curl 검증을 정리한다."
tags: ["Go", "File Upload", "Vercel", "Blob", "Security", "curl"]
sample: false
---

## 01. GoLang으로 시작하기

오늘은 GoLang으로 파일 업로드 서비스를 구현해봅시다. 사실 Python이나 Java, 심지어 CLang으로도 파일 업로드를 구현해 봤는데 GoLang으로 개발을 하는건 첨이긴 합니다. 그래서 일단 GoLang을 썼을 때의 메리트부터 알아보고 이후 설계부터 구현, 테스트, 보안 패치 등을 진행해보겠습니다.

보통 웹사이트를 만든다고 하면, 프론트는 재껴놓고 백엔드의 관점을 봤을 때 Java를 사용하는 Spring, js를 사용하는 node 아니면 빠르게 서버 올려서 가볍게 사용하려면 python이 대표적으로 사용됩니다. 그러면 왜 저런 쟁쟁한 모델을 놔두고 GoLang을 써야할까요? 하다못해 게임서버도 C++을 쓰는데 그죠?

일단 처음 GoLang을 공부햇을 때 공업용 언어라는 느낌이 강했습니다. 대부분의 장점 어필이 학문이나 연구 목적보다는 실제 서비스에 최적화하고자 하는 노력이 보였습니다. 공식 문서에서도 소프트웨어 공학에 맞도록 배포, 유지보수, 컴파일 등에서 이점을 주었다고 언급합니다.

이후는 개발을 진행하면서 차차 알아보도록 합시다.

## 02. 요구사항과 첫 화면

자, 설계입니다. 조건은 다음과 같습니다. 원래는 api 명세서 쓰고 DB 설계하고 하면서 들어가야 하지만 지금은 비교적 목적이 간단하고 명확하므로 기능 명세서는 다음 정도로 정의하도록 합시다.

기능적 요구사항

- 웹사이트로 들어가서 파일 업로드가 가능한가
- 웹사이트로 들어가서 파일 다운로드 링크 발급받을 수 있는가
- 다운로드 링크로 들어가서 파일 설치 가능한가
- 위 모든 기능이 curl 기반으로도 작동하는가

비기능적 요구사항

- 업로드 시 타입, 확장자, 경로 등의 보안 처리가 되었는가
- png의 4.5mb 이하 파일만 들어오는가

원래는 계정 및 권한까지 할려다가 서버 결제를 하기에는 지갑이 좀 가벼운 상태라 vercel의 blob를 활용하기로 하였습니다. 이미 어지간한 서버 무료체험은 다 써버려가지고. 암튼 자연스럽게 아키텍쳐 구조는 그렇게 정해졌습니다.

구현 진행해봅시다. GoLang은 재밌게도 별도의 프레임워크 없이 서버를 올릴 수 있습니다. 또한 Vercel은 Go로 작성된 HTTP Handler를 서버리스 함수 형태로 배포할 수 있습니다. 때문에 html 및 go만 이용해서 간단하게 진행하겠습니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/go-file-upload-share/hello-world.png' | relative_url }}" alt="localhost에서 Hello World와 서버 상태 확인 링크를 표시한 첫 화면" style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">[그림 1] Go 서버에서 HTML을 반환하는 첫 화면</figcaption>
</figure>

일단 HTML로 필요한 페이지부터 임시로 모두 제작하겠습니다. 이후 정부 보안 가이드라인 기반으로 다음과 같은 항목에 조치를 진행하였습니다.

- 서버 PNG 형식 및 파일명 검증
- 이미지 처리 자원(용량) 제한
- CSP 및 프레임 삽입 방지 정책 구현

대표 화면입니다. HTML밖에 없어서 2010년대 어디 웬 이상한 페이지 느낌이 좀 나긴 하는데 중요한 건 아니니 넘어가겠습니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/go-file-upload-share/upload-form-local.png' | relative_url }}" alt="PNG 한 개와 최대 4MB 제한을 안내하는 로컬 업로드 폼" style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">[그림 2] 로컬 업로드 화면. 공유 기능과 배포용 업로드 키 입력란을 연결하기 전 단계다.</figcaption>
</figure>

이제 실제 go를 이용해서 백엔드 구현을 진행하겠습니다. 지정한 에러코드는 다음과 같습니다.

- 정상 : 201 + 파일 생성
- 위장 및 손상 : 415
- 경로 조작 파일명 : 400
- 용량 초과 : 413
- 저장 파일 URL 다운로드 링크 없이 직접 접근 : 404

## 03. 실제 구현에 맞춰 구조 정리하기

먼저 용량부터 정리합시다. 앞에서는 4.5MB를 요구사항으로 잡았지만, 최종 구현에서는 **파일 자체는 4MB(4,000,000바이트), multipart 요청 전체는 4MiB(4,194,304바이트)**로 제한했습니다. 파일 외에도 폼의 경계 문자열과 헤더, 업로드 키가 요청에 들어가기 때문입니다. Vercel Functions의 기본 요청 본문 한도인 4.5MB를 파일 크기로 그대로 쓰지 않고 여유를 둔 것입니다. [Vercel 요청 크기 제한](https://vercel.com/docs/functions/limitations#request-body-size)

처음 언급한 Go의 방향은 Rob Pike의 [Go at Google: Language Design in the Service of Software Engineering](https://go.dev/talks/2012/splash.article)에서도 확인할 수 있습니다. 이 글에서는 느린 빌드, 의존성 관리, 큰 코드베이스의 읽기와 유지보수를 설계 배경으로 설명합니다. 그렇다고 이번 실습에서 다른 언어보다 빠르다는 성능 비교까지 한 것은 아닙니다. 여기서는 HTTP 서버, 템플릿, PNG 처리, 난수 생성과 테스트를 표준 라이브러리로 구성할 수 있다는 점을 활용했습니다.

최종 흐름은 다음과 같습니다.

```text
브라우저 HTML 폼 / curl
          │ POST /api/upload
          ▼
Go 서버: 업로드 키 확인 → 파일명·MIME·용량 검증 → PNG 재인코딩
          │
          ├─ 로컬 개발: 비공개 uploads/ 폴더
          └─ 외부 배포: 비공개 Vercel Blob
          │ 저장 성공 후
          ▼
공유 링크 /s/<공유 ID> 발급
          │
          ▼
공유 페이지 → /download/<공유 ID>
          │ 메타데이터·크기·SHA-256 확인
          ▼
PNG 파일을 첨부 다운로드로 반환
```

클라이언트가 Blob에 직접 올리는 구조가 아닙니다. Go 서버가 파일을 검사하고 저장까지 수행합니다. 별도 DB는 두지 않았고 파일 정보도 저장소에 함께 보관합니다. Blob 사용 자체가 계정 시스템을 대신하는 것도 아닙니다. 이번에는 회원가입 없이 **업로드 키를 아는 사람만 업로드하고, 공유 링크를 아는 사람은 다운로드하는 정책**으로 범위를 정했습니다.

파일은 아래와 같이 나눴습니다.

```text
main.go                      서버 시작·종료, 시간 제한
internal/server/router.go    라우팅, 템플릿, 공통 보안 헤더
internal/server/upload.go    multipart 처리, 인증, 저장 호출
internal/server/share.go     공유 페이지와 다운로드
internal/server/limits.go    요청 횟수·동시 처리 제한
internal/upload/png.go       파일명·PNG 검증, 재인코딩
internal/storage/local.go    로컬 파일 저장
internal/storage/share.go    메타데이터, 공유 ID, 무결성 확인
internal/storage/blob.go     Blob 저장과 공유 저장량 장부
web/index.html               업로드 폼
web/upload-result.html       업로드 결과
web/share.html               공유 파일과 다운로드 링크
```

개발할 때는 `make dev`로 서버를 실행했습니다. 이 모드에서는 요청마다 HTML을 읽으므로 화면을 고치고 새로고침하면 바로 반영됩니다. Go 코드를 고치면 서버는 다시 실행해야 합니다. 배포 빌드는 HTML을 실행 파일에 포함하므로 배포본의 화면 수정에는 재배포가 필요합니다.

## 04. 업로드 요청과 PNG 검증

웹과 curl은 같은 `POST /api/upload`를 사용합니다. HTML 폼은 `multipart/form-data`로 보내고, 서버는 `file` 필드에 파일이 정확히 한 개 들어왔는지 확인합니다. 브라우저에는 HTML 결과를, 일반 curl 요청에는 JSON을 반환합니다.

요청 본문은 파싱하기 전에 제한합니다. `Content-Length`만 믿지 않고 실제 읽는 양에도 상한을 둡니다. 다음은 `upload.go`의 관련 부분입니다.

```go
r.Body = http.MaxBytesReader(w, r.Body, maxRequestBytes)
defer r.Body.Close()

err := r.ParseMultipartForm(maxRequestBytes)
if r.MultipartForm != nil {
    defer r.MultipartForm.RemoveAll()
}
```

파싱 오류는 요청 형식 오류와 크기 초과를 구분해 처리합니다. 이후 파일 개수, 업로드 키, 빈 파일 여부, 파일 크기, 원본 파일명, 선언된 MIME을 검사합니다. `accept=".png,image/png"`는 파일 선택을 돕는 브라우저 설정일 뿐이므로 서버에서도 다시 확인해야 합니다.

파일명 검증도 단순히 `.png`로 끝나는지만 보는 것이 아닙니다. Go의 multipart 파서는 `FileHeader.Filename`에서 디렉터리 부분을 제거할 수 있으므로, **원래 `Content-Disposition` 헤더의 filename 값을 별도로 검사**했습니다.

```go
_, params, err := mime.ParseMediaType(file.Header.Get("Content-Disposition"))
if err != nil {
    writeUploadResult(w, r, http.StatusBadRequest,
        uploadResult{Error: "파일명 형식이 올바르지 않습니다."})
    return
}
name := params["filename"]
if err := upload.ValidateName(name); err != nil {
    writeUploadResult(w, r, http.StatusBadRequest,
        uploadResult{Error: err.Error()})
    return
}
```

`ValidateName`은 `/`, `\`, `:`, `..`, 제어문자와 보이지 않는 서식 문자, 잘못된 UTF-8, 앞뒤 공백과 200바이트 초과 이름을 거부합니다. 확장자는 대소문자를 정규화한 뒤 `.png`만 허용합니다.

이후에는 실제 바이트를 확인합니다. 클라이언트가 붙인 `Content-Type`은 PNG 또는 일반 바이너리만 허용하되, 그것만으로 PNG라고 판단하지 않습니다. `NormalizePNG`의 핵심 처리는 다음과 같습니다.

```go
if http.DetectContentType(data) != "image/png" {
    return nil, ErrPNG
}
config, err := png.DecodeConfig(bytes.NewReader(data))
if err != nil {
    return nil, ErrPNG
}
if config.Width <= 0 || config.Height <= 0 ||
    config.Width > MaxDimension || config.Height > MaxDimension ||
    int64(config.Width)*int64(config.Height) > MaxPixels {
    return nil, ErrTooLarge
}
img, err := png.Decode(bytes.NewReader(data))
if err != nil {
    return nil, ErrPNG
}
var output boundedBuffer
if err := png.Encode(&output, img); err != nil {
    return nil, err
}
return output.Bytes(), nil
```

가로·세로 각각 최대 4096픽셀, 총 400만 픽셀인지 확인한 후 전체 디코딩을 합니다. 파일 크기는 작아도 풀었을 때 메모리를 많이 쓰는 이미지를 제한하려는 목적입니다. 새로 인코딩하는 출력 버퍼도 4MB를 넘지 못하게 했습니다.

원본 바이트를 그대로 저장하지 않고 디코딩한 픽셀로 PNG를 다시 만들기 때문에 원본 메타데이터나 파일 뒤에 붙은 부가 데이터는 보존하지 않습니다. 따라서 업로드 크기와 저장 크기는 달라질 수 있습니다. 다만 재인코딩을 했다는 이유로 모든 악성 파일을 탐지한다고 볼 수는 없습니다.

## 05. 원본 파일명, 저장 이름, 공유 ID는 어떻게 정했나

파일을 숨기는 부분은 조금 중요하게 보고 갑시다. 여기서 한 방식은 **파일명이나 경로를 암호화한 것이 아니라, 원본 이름과 관계없는 암호학적 난수 식별자로 대체한 것**입니다. 이름을 복호화해서 원본을 찾는 구조가 아닙니다. 원본 이름과 저장 이름의 관계는 메타데이터가 가지고 있습니다.

암호화, 난수 생성, 해시는 각각 용도가 다릅니다. 이번 구현에서는 다음과 같이 구분했습니다.

| 값 | 생성·보관 방식 | 쓰는 곳 |
| --- | --- | --- |
| 원본 파일명 | 입력값 검증 후 메타데이터에 보관 | 화면 표시, 다운로드 파일명 |
| 저장 이름 | `crypto/rand` 16바이트 → 32자리 16진수 + `.png` | 로컬 실제 파일명, Blob에서는 논리적 이미지 이름 |
| 공유 ID | 별도의 `crypto/rand` 32바이트 → 64자리 16진수 | 공유·다운로드 URL, 메타데이터 조회 |
| SHA-256 | 재인코딩된 PNG 바이트의 해시 | 읽은 파일과 저장 정보의 일치 확인 |

같은 이름의 이미지를 여러 번 올려도 매번 새로운 난수를 생성합니다. 원본 파일명, 업로드 시간, 순번을 이어 붙이거나 원본 파일명의 해시를 공유 ID로 사용하지 않았습니다. 그래서 외부에서 `1.png`, `2.png`처럼 다음 파일을 순서대로 찾아가는 구조가 아닙니다.

Blob 저장 코드에서 두 식별자를 만드는 부분은 다음과 같습니다. 이름과 ID는 서로 다른 난수 호출로 생성하고, 난수 생성에 실패하면 저장을 중단합니다.

```go
var id [32]byte
var name [16]byte
if _, err := rand.Read(id[:]); err != nil {
    return Record{}, err
}
if _, err := rand.Read(name[:]); err != nil {
    return Record{}, err
}
digest := sha256.Sum256(data)
record := Record{
    ID:           hex.EncodeToString(id[:]),
    Filename:     filename,
    StoredName:   hex.EncodeToString(name[:]) + ".png",
    Size:         int64(len(data)),
    OriginalSize: originalSize,
    SHA256:       hex.EncodeToString(digest[:]),
    CreatedAt:    time.Now().UTC(),
}
```

`crypto/rand`는 보안용 난수 생성에 사용하는 Go 표준 패키지입니다. 16진수 변환은 바이트를 URL과 파일명에 쓰기 편한 문자로 표현하는 과정이지 암호화가 아닙니다. [Go crypto/rand 문서](https://pkg.go.dev/crypto/rand)

### 로컬에서는 파일과 메타데이터를 나눠 저장

로컬 개발에서는 프로젝트의 `uploads/`를 사용합니다. 기본 저장 폴더를 웹 정적 파일 경로로 등록하지 않았습니다.

```text
uploads/
├── <32자리 저장 이름>.png
└── share_<64자리 공유 ID>.json
```

JSON에는 공유 ID, 원본 파일명, 저장 이름, 원본·저장 크기, 생성 시각과 SHA-256이 들어갑니다. 공유 ID로 JSON을 찾고, JSON 안의 저장 이름으로 PNG를 찾습니다. 원본 파일명은 경로를 만드는 데 쓰지 않습니다.

폴더는 `0700`, 파일은 `0600`으로 생성합니다. 저장 폴더를 `os.OpenRoot`로 열고 그 안에서만 파일을 생성합니다. 파일 생성 플래그에 `O_EXCL`을 넣어 이름이 충돌하더라도 기존 파일을 덮어쓰지 않게 했습니다.

```go
name := hex.EncodeToString(random[:]) + ".png"
file, err := root.OpenFile(name, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
if err != nil {
    return "", err
}
```

이미지가 완전히 기록된 뒤 공유 메타데이터를 저장하고, 중간에 실패하면 불완전한 파일을 정리합니다. 읽을 때도 일반 파일인지, 크기가 제한 안에 있는지 확인하며 심볼릭 링크는 거부합니다. 단, 저장 폴더와 상위 디렉터리를 관리자가 통제해야 한다는 운영 전제는 남습니다.

### 배포에서는 Blob 객체 하나에 묶어 저장

Vercel 배포에서는 로컬 업로드 폴더를 영구 저장소로 쓰지 않습니다. `STORAGE_BACKEND=blob`을 선택하면 다음처럼 비공개 객체에 저장합니다.

```text
비공개 Blob 저장소
├── shares/<64자리 공유 ID>.json
└── system/budget.json
```

`shares/` 아래 JSON 하나에 메타데이터와 이미지 데이터를 같이 넣습니다. Go의 JSON 인코딩에서 `[]byte`는 Base64 문자열로 저장됩니다. **Base64 역시 암호화가 아닙니다.** 접근이 허용된 사람은 디코딩할 수 있으므로, 저장소를 비공개로 만들고 토큰을 서버에서만 쓰는 것이 중요합니다.

```go
type blobEnvelope struct {
    Record Record `json:"record"`
    Data   []byte `json:"data"`
}

payload, err := json.Marshal(blobEnvelope{Record: record, Data: data})
if err != nil {
    return Record{}, err
}
if len(payload) > maxEnvelopeBytes {
    return Record{}, upload.ErrTooLarge
}
if err := b.reserve(ctx, int64(len(payload))); err != nil {
    return Record{}, err
}
if err := b.put(ctx, "shares/"+record.ID+".json", payload, ""); err != nil {
    return Record{}, err
}
```

이미지와 메타데이터를 따로 쓰다가 한쪽만 성공하는 상태를 피하려고 묶었습니다. 대신 Base64 때문에 저장량이 늘어납니다. Blob에서는 `stored_name`이라는 응답 값이 있어도 그 이름의 PNG 객체가 별도로 생성되는 것은 아닙니다. 실제 객체 경로는 `shares/<공유 ID>.json`입니다.

업로드 응답에 전달하는 주소도 Blob 주소가 아닙니다. 서버에 설정한 `PUBLIC_BASE_URL`과 공유 ID로 만듭니다.

```go
ShareURL:    h.baseURL + "/s/" + record.ID,
DownloadURL: h.baseURL + "/download/" + record.ID,
```

요청의 `Host`나 `X-Forwarded-Host`를 그대로 붙이면 공격자가 링크의 도메인에 영향을 줄 수 있으므로 고정된 출처를 사용합니다. 조회 ID 역시 `^[a-f0-9]{64}$` 형식만 허용합니다. 사용자가 임의 경로를 넣어 다른 파일을 읽게 하지 않는 것입니다.

정리하면, **무작위 이름은 예측과 충돌을 어렵게 하고, 경로 검증은 저장 영역 밖 접근을 막으며, 비공개 저장소와 서버 토큰은 직접 접근을 제한**합니다. 이름을 어렵게 만드는 것 하나만으로 보안 처리를 끝내지는 않았습니다. 공유 링크는 그 자체가 다운로드 권한이므로 링크가 유출되면 다른 사람도 파일을 받을 수 있습니다.

## 06. 공유 페이지와 다운로드 구현

업로드 저장이 성공하면 아래 결과 화면을 반환합니다. 설명을 줄이고 파일명·전송 크기·공유 주소만 남겼습니다. 공유 파일 열기를 누르면 다운로드 페이지로 이동합니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/go-file-upload-share/upload-result.png' | relative_url }}" alt="파일명과 전송 크기, 공유 주소와 공유 파일 열기 링크를 표시하는 업로드 결과" style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">[그림 3] 외부 배포 주소에서 PNG 업로드 후 공유 링크를 발급받은 화면</figcaption>
</figure>

공유 페이지와 다운로드는 같은 ID를 사용하지만 반환하는 내용이 다릅니다. `/s/<ID>`는 HTML이고 `/download/<ID>`는 PNG입니다. 다운로드 코드에서는 먼저 저장소에서 ID에 해당하는 파일을 검증해 읽습니다.

```go
func (h shareHandler) download(w http.ResponseWriter, r *http.Request) {
    record, data, err := h.store.ReadShared(r.Context(), r.PathValue("id"))
    if err != nil {
        http.NotFound(w, r)
        return
    }
    w.Header().Set("Content-Type", "image/png")
    w.Header().Set("Content-Disposition",
        mime.FormatMediaType("attachment",
            map[string]string{"filename": record.Filename}))
    http.ServeContent(w, r, record.Filename, record.CreatedAt,
        bytes.NewReader(data))
}
```

`ReadShared`에서 ID, 저장 이름, 원본 파일명, 크기와 SHA-256을 검사합니다. `Content-Disposition`은 문자열을 직접 이어 붙이지 않고 `mime.FormatMediaType`으로 만듭니다. 화면과 응답에 표시할 원본 이름은 유지하면서, 실제 저장 경로는 노출하지 않는 방식입니다. `http.ServeContent`를 사용해 HEAD와 Range 요청도 처리합니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/go-file-upload-share/share-page.png' | relative_url }}" alt="공유된 PNG의 이름과 다운로드 크기, PNG 다운로드 링크를 표시하는 페이지" style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">[그림 4] 공유 링크로 접속한 다운로드 화면</figcaption>
</figure>

공유 링크를 받은 사람은 업로드 키 없이 다운로드할 수 있습니다. 업로드 키는 파일을 추가하는 권한이고, 공유 ID는 해당 파일을 받기 위한 식별자라는 차이가 있습니다. 아직 링크 만료나 사용자별 다운로드 권한은 구현하지 않았습니다.

## 07. 정부 가이드 기준으로 추가한 보안 조치

기준으로 삼은 문서는 행정안전부의 [소프트웨어 개발보안 가이드 2021 수정배포본](https://www.mois.go.kr/frt/bbs/type001/commonSelectBoardArticle.do?bbsId=BBSMSTR_000000000015&nttId=88956)입니다. 관련 항목을 이 서비스에 맞게 적용했으며, 전체 가이드 준수 인증을 받았다는 의미는 아닙니다.

| 가이드 항목 | 적용한 처리 |
| --- | --- |
| 업로드·다운로드 파일 검증, 위험한 형식 파일 업로드 | 확장자·실제 MIME·PNG 디코딩, 크기 제한, 재인코딩, 비공개 저장 |
| 경로 조작 및 자원 삽입 | 원본 이름의 경로 문자 거부, 난수 이름, 고정 형식 ID, 로컬 `os.Root` |
| 크로스사이트 스크립트 | `html/template` 이스케이프, CSP, `nosniff`, 첨부 다운로드 |
| 크로스사이트 요청 위조 | Go `CrossOriginProtection`, 상태 변경 요청은 POST |
| 적절한 인증 없는 중요기능 허용·부적절한 인가 | 외부 업로드에 키 필수, 링크 보유자 다운로드 정책 명시 |
| 오류 메시지 정보노출 | 저장 경로·토큰·상세 오류를 사용자 응답에서 제외 |

공통 응답에는 다음 헤더를 적용했습니다.

```go
w.Header().Set("Content-Security-Policy",
    "default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
w.Header().Set("X-Frame-Options", "DENY")
w.Header().Set("X-Content-Type-Options", "nosniff")
w.Header().Set("Referrer-Policy", "no-referrer")
w.Header().Set("Cache-Control", "no-store")
w.Header().Set("X-Robots-Tag", "noindex, nofollow")
```

원본 파일명을 결과 화면에 다시 보여주므로 HTML 이스케이프도 필요합니다. 파일 이름에 HTML 문자가 들어가더라도 템플릿에서 실행 가능한 태그로 해석되지 않게 합니다. CSP는 여기에 더한 방어입니다.

업로드 키는 웹에서는 비밀번호 입력 필드, curl에서는 `Authorization: Bearer` 헤더로 받습니다. 쿼리 문자열은 URL 기록에 남기 쉬우므로 인증 수단으로 사용하지 않습니다. 비교할 때는 양쪽 값을 SHA-256으로 고정 길이로 만든 뒤 `subtle.ConstantTimeCompare`를 사용합니다. 이것은 키 비교 방식이지 사용자 비밀번호 DB를 구현한 것은 아닙니다.

다른 출처의 브라우저 쓰기 요청은 차단하지만, 출처 헤더가 없는 curl까지 막는 정책은 아닙니다. 따라서 출처 검증과 업로드 인증은 별개로 적용합니다. 키와 Blob 토큰은 서버 환경 변수에 두고, HTML·JSON·소스 저장소에 넣지 않았습니다.

또 하나는 자원 제한입니다. 업로드는 프로세스당 동시 2개, 분당 20번 시도로 제한하고 공유·다운로드는 동시 8개로 제한했습니다. 로컬 저장 한도는 PNG 100개·100MB입니다.

서버리스에서는 인스턴스마다 메모리가 다르므로 프로세스 안의 카운터만으로 전체 저장량을 제한할 수 없습니다. 그래서 Blob에는 `system/budget.json`이라는 공유 장부를 추가했습니다. 캐시를 우회해 읽고, 읽었던 버전의 ETag와 일치할 때만 갱신하도록 조건부 쓰기를 합니다. 동시에 수정해 충돌하면 다시 읽어 재시도합니다.

Blob 장부는 이미지·메타데이터의 Base64 저장량을 포함해 최대 100개·100MB, 저장 예약은 분당 20회입니다. 저장 예약 후 네트워크 오류가 나면 실제 저장 여부가 불명확할 수 있어 예약량을 되돌리지 않습니다. 한도가 실제 파일보다 먼저 소진될 수 있지만, 한도를 적게 계산해 초과 저장하는 쪽을 피한 선택입니다. 이 장부가 전체 다운로드 트래픽이나 클라우드 비용까지 제한하는 것은 아닙니다.

## 08. Vercel 배포와 curl 확인

외부에서 접속할 수 있는 주소는 [Go Image Share](https://go-image-share-cprtmchzh.vercel.app)입니다. 업로드에는 운영자가 보관한 키가 필요하며, 본문에는 실제 키를 공개하지 않습니다.

배포에서는 루트의 `main.go`, `go.mod`와 `framework: go` 설정을 사용했습니다. `PORT` 환경 변수로 수신 포트를 정하고, 검증된 같은 Go 핸들러를 실행합니다. 별도 프레임워크나 Node 서버는 추가하지 않았습니다. [Vercel Go 런타임 문서](https://vercel.com/docs/functions/runtimes/go)

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "go"
}
```

설정은 `STORAGE_BACKEND=blob`, `BLOB_READ_WRITE_TOKEN`, `UPLOAD_KEY`, `PUBLIC_BASE_URL` 네 가지로 나눴습니다. Blob 토큰은 저장소 접근용이고 업로드 키는 서비스 이용자 인증용입니다. 둘을 같은 키로 쓰는 것이 아닙니다. Blob 저장소는 비공개로 연결했으며, Go 어댑터는 [Vercel 공식 storage SDK 소스](https://github.com/vercel/storage/tree/main/packages/blob/src)를 참고한 HTTP API v13 요청을 보냅니다. 공식 Go SDK를 사용한 것으로 표현해서는 안 되고, API 변경 시 어댑터를 점검해야 합니다.

### curl로 업로드

`UPLOAD_KEY` 환경 변수에 발급받은 키를 설정한 상태에서 실행합니다. 키 값을 명령어에 직접 적으면 터미널 기록이나 캡처에 남을 수 있으므로 아래 예제에는 환경 변수만 사용했습니다.

```bash
curl -f -i \
  -H "Authorization: Bearer $UPLOAD_KEY" \
  -F 'file=@image.png' \
  https://go-image-share-cprtmchzh.vercel.app/api/upload
```

정상 요청은 `201 Created`와 JSON을 반환합니다. `share_url`은 공유 페이지, `download_url`은 파일 응답 주소입니다. 그 외에는 원본 파일명과 크기, 논리적 저장 이름, 재인코딩 후 크기가 들어갑니다. 캡처에서 실제 업로드한 이미지의 전송 크기와 저장 크기는 모두 73,507바이트였습니다. 모든 이미지가 원본과 같은 크기로 저장된다는 뜻은 아닙니다.

### curl로 다운로드

업로드 응답의 `download_url`을 그대로 사용하면 됩니다. 공유 페이지 주소만 있다면 `/s/`를 `/download/`로 바꾸고 같은 공유 ID를 사용합니다.

```bash
curl -fL \
  'https://go-image-share-cprtmchzh.vercel.app/download/공유ID' \
  -o image.png
```

여기서 `공유ID`는 실제 발급받은 64자리 값으로 바꿉니다. `-f`는 HTTP 오류를 실패로 처리하고, `-L`은 리다이렉트를 따르며, `-o`는 저장할 로컬 파일 이름을 정합니다. 다운로드에는 업로드 키가 필요하지 않습니다.

<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/go-file-upload-share/curl-download.png' | relative_url }}" alt="curl로 공유 파일을 image.png에 저장하고 73507바이트 다운로드를 완료한 터미널" style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">[그림 5] curl 다운로드에서 73,507바이트 전송을 완료한 실제 결과</figcaption>
</figure>

### 정상 요청과 거부 요청 확인

Go 1.27.4 환경에서 아래 명령을 실행했고 테스트·정적 분석·경쟁 상태 검사 모두 통과했습니다. 테스트는 실제 업로드 폴더 대신 임시 폴더와 테스트 서버를 사용합니다.

```bash
make check
go test -race ./...
```

검증 결과는 환경을 구분해야 합니다. 예를 들어 파일명에 `../`를 넣는 업로드와 URL 경로 자체를 조작하는 요청은 서버에 도달하는 단계가 다릅니다.

| 확인한 요청·상태 | 결과 | 확인 환경 |
| --- | --- | --- |
| 정상 PNG 업로드 | 201, 공유 URL 발급 | 로컬·외부 배포 |
| 업로드 키 누락·불일치 | 401 | Go 테스트·외부 배포 |
| 실제 내용이 PNG가 아닌 파일, MIME 위장 | 415 | Go 테스트·외부 배포 |
| 손상 PNG | 415 | Go 테스트 |
| 업로드 파일명 `../sample.png` | 400 | Go 테스트·외부 배포 |
| 파일·요청 크기 또는 해상도 초과 | 413 | Go 테스트 |
| 다른 출처의 쓰기 요청 | 403 | Go 테스트·외부 배포 |
| 없는 공유 ID | 404 | Go 테스트·외부 배포 |
| 로컬 `/uploads/` 경로 직접 접근 | 404 | 로컬 curl |
| 비공개 Blob 원본에 인증 없이 접근 | 403 | 외부 curl |
| 다운로드·HEAD·Range | 200·200·206 | 외부 curl |
| 요청 횟수 초과 | 429 | Go 테스트·로컬 curl |
| 저장량 초과·동시 장부 충돌 처리 | 한도 거부·조건부 갱신 검증 | 로컬·Blob 모의 서버 테스트 |

앞에서 정한 저장 파일 직접 접근 404는 앱의 로컬 저장 경로를 기준으로 한 것입니다. 배포된 비공개 Blob의 원본 주소는 인증 없이 요청했을 때 403으로 거부됐습니다. URL에 `/s/../../etc/passwd`를 넣은 요청도 확인했는데, 이 요청은 Go 핸들러에 도달하기 전에 Vercel에서 400으로 차단됐습니다.

별도의 1×1 PNG로 외부 업로드·다운로드를 반복한 검사에서는 재인코딩된 74바이트 파일의 SHA-256이 일치했습니다. 재배포 후에도 이전 공유 링크가 열리고 같은 파일이 내려왔습니다. 이 검사는 앞의 73,507바이트 사용자 이미지 캡처와 별개입니다. PNG를 재인코딩하므로 해시 비교 기준은 업로드 전 원본이 아니라 **검증 후 저장한 PNG**입니다.

## 09. 배운 점과 남은 작업

처음에는 파일을 받아 폴더에 넣고 주소만 주면 끝날 것 같았는데, 실제로는 입력 검증과 저장, 공유 권한이 각각 다른 문제였습니다. 파일명을 무작위로 바꾸는 일과 경로 접근을 제한하는 일도 같은 처리가 아니었습니다. 원본 이름은 사용자에게 보여주기 위해 남기고, 서버가 사용하는 이름과 외부에서 접근하는 ID는 분리하는 쪽으로 구현했습니다.

Go에서는 이 과정을 표준 라이브러리로 연결할 수 있었습니다. HTTP 요청을 받아 PNG를 검사하고, 저장소 인터페이스를 통해 로컬과 Blob을 바꾸고, 동일한 공유 핸들러로 다운로드를 제공했습니다. 이번 실습에서 확인한 장점은 이런 구성과 테스트 도구를 함께 사용할 수 있다는 점입니다.

물론 여기까지가 일반 파일 공유 서비스의 완성은 아닙니다. 현재는 PNG만 받으며 파일 삭제 UI, 자동 만료, 사용자별 권한, 악성코드 검사 기능은 없습니다. 링크를 아는 사람은 파일을 받을 수 있고, 프로세스별 요청 제한은 전체 인스턴스의 트래픽 제한과 다릅니다. SHA-256도 이미지와 메타데이터를 동시에 바꿀 수 있는 공격자까지 막아주는 인증 수단은 아닙니다.

다음에 확장한다면 공유 만료와 삭제 기능을 먼저 붙이고, 파일과 메타데이터를 분리한 저장 구조 및 전체 인스턴스에 적용되는 요청 제한을 검토할 수 있겠습니다. 이번에는 웹과 curl 양쪽에서 업로드·공유·다운로드가 동작하고, 외부 주소에서 검증 가능한 단계까지 구현했습니다.
