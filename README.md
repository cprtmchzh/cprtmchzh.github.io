# Portfolio + Markdown Archive

아이보리 기반의 미니멀한 개인 포트폴리오입니다. Home / Projects / Archive / Scraps / About과 공통 Markdown 상세 페이지를 제공합니다.

새 글은 `_templates/`의 Markdown 양식을 복사해 추가합니다. 프로젝트 원본은 `_projects/*.md`, 게시글은 `_posts/*.md`, 스크랩은 `_data/scraps.yml`에서 관리합니다.

## 글 추가 / 수정

### 매일 보안 스크랩 기록하기

첫 화면의 About 바로 위에 있는 `Scraps` 박스는 `/scraps/`로 연결됩니다.
스크랩은 `_data/scraps.yml` 한 파일에 작성하며 최신 날짜부터 카드 목록으로 표시됩니다. 원문 미리보기는 접힌 상태로 표시되며 `원문 펼치기`로 전체 내용을 볼 수 있습니다.

1. `_templates/SCRAP_TEMPLATE.yml`의 항목을 `_data/scraps.yml`에 복사합니다. 첫 기록을 넣을 때는 빈 배열 `[]`를 지웁니다.
2. `date`는 `"2026-11-26"`처럼 따옴표로 감싼 날짜로 작성합니다. 같은 날짜의 자료를 여러 항목으로 추가할 수 있습니다.
3. `title`, X 원문 `url`, 사건을 설명하는 `summary`를 채우고, 필요하면 `note`, `tags`, `source_url`을 추가합니다. `summary`에는 출처를 확인한 사건의 경위와 영향을 3문장 안팎으로 정리합니다.
4. 원문을 확인한 후 `published: true`로 바꾸고 커밋합니다. `published: false`는 공개 목록에서 제외됩니다.

공개 저장소이므로 게시하지 않은 항목도 소스에서는 보입니다. 초안에 비공개 정보는 넣지 않습니다.
스크랩은 Archive 게시글 수와 목록에 포함되지 않습니다. 데이터가 비어 있으면 빈 상태 안내가 표시됩니다.

### Archive 글 작성하기

1. `_templates/POST_TEMPLATE.md`를 복사하여 `_posts/YYYY-MM-DD-title.md`로 저장합니다.
2. `category_slug` 중 하나를 선택합니다: `development`, `ctf-wargame`, `bug-bounty`, `technical-writing`, `research-conference`, `achievements`.
3. Markdown 내용은 `##`, `###`, 코드 블록, 표, 이미지로 작성합니다. 오른쪽 목차가 자동 생성됩니다.
4. 변경 내용을 커밋하고 GitHub의 배포 브랜치에 푸시하면 Jekyll이 새 페이지를 빌드합니다.

프로젝트는 `_templates/PROJECT_TEMPLATE.md`를 복사해 `_projects/ID.md` 하나만 작성합니다.

- `title`, `description`, `tags`, `category`, `type`이 메인과 Projects 목록에도 함께 반영됩니다.
- `description`을 비우면 본문 첫 문단을 자동으로 요약으로 사용합니다. 직접 작성한 요약이 있으면 그 내용을 우선합니다.
- 분류는 `development`(개발), `security`(보안), `documentation`(문서) 중 하나를 사용합니다. `category_ko`는 상세 페이지의 분류 이름입니다.
- `date`를 기준으로 최신순 정렬합니다. 링크는 프로젝트 파일 이름에서 자동 생성됩니다.
- 파일을 삭제하면 메인·목록·프로젝트 개수·Focus 태그에서도 함께 제거됩니다.
- `published: false`인 프로젝트는 메인과 목록에 표시하지 않습니다.
- 본문의 `##`, `###` 제목으로 상세 페이지 목차를 자동 생성합니다.

본문 이미지는 글 종류와 파일명에서 날짜·확장자를 제외한 슬러그에 따라 보관합니다.

- 프로젝트 `_projects/ID.md`: `assets/project/ID/`
- 아카이브 `_posts/YYYY-MM-DD-title.md`: `assets/archive/title/`
- 프로필 등 공통 이미지: 기존 공통 경로를 사용합니다.

예를 들어 MongoBleed 캡처는 `assets/archive/mongobleed-poc-analysis/`, LinkGuard 이미지는 `assets/project/linkguard/`에 둡니다. 이미지가 없는 글의 폴더는 `.gitkeep`으로 유지합니다. 썸네일을 지정할 때도 해당 글의 폴더 경로를 사용합니다.

모든 본문 이미지는 아래처럼 `<figure>`와 `<figcaption>`으로 작성합니다. 이미지와 설명을 가운데 정렬하고, 설명은 작은 글씨로 이미지 바로 아래에 둡니다. `[그림 N]` 번호는 글마다 1부터 시작하며, 필요한 출처도 설명에 함께 적습니다.

```html
<figure style="margin: 0; text-align: center;">
  <img src="{{ '/assets/archive/글-슬러그/파일명.png' | relative_url }}"
       alt="이미지가 전달하는 내용을 설명"
       style="display: block; margin: 0 auto;">
  <figcaption style="margin-top: 0; font-size: 0.85em;">
    [그림 1] 이미지 설명. 출처가 있다면 함께 표기.
  </figcaption>
</figure>
```

이미지를 옮길 때는 본문의 `src`, 썸네일과 관련 링크를 함께 수정합니다. 이미지 아래에 별도 Markdown 기울임 문단을 붙이지 않고 `<figcaption>` 안에 설명을 작성합니다.

## 사이트 설정과 디자인

- `_data/profile.yml` — 이름, 프로필, 관심 분야, GitHub
- `_projects/*.md` — 프로젝트 제목·설명·태그·분류·본문의 단일 원본
- `_data/categories.yml` — 6개 아카이브 카테고리
- `_layouts/article.html` — Projects/Archive 공통 상세 페이지
- `assets/css/ui-components.css` — 프로젝트 카드와 우측 박스의 공통 스타일
- `assets/css/post-minimal.css` — Markdown 본문 스타일
- `assets/js/post-minimal.js` — 자동 목차 및 위치 추적
- `assets/css/list-common.css` — Projects/Archive 공통 기초 스타일

목록에서 **필터된 항목이 6개 이상이면 내부 스크롤**이 적용됩니다. 게시글은 같은 카테고리 목록으로 돌아가거나 `/archive/index.html`을 열 수 있습니다.

## 로컬 확인과 배포

Ruby와 Bundler가 설치된 환경에서 다음 명령으로 빌드하거나 미리 볼 수 있습니다.

```sh
bundle install
bundle exec jekyll build
bundle exec jekyll serve
```

로컬 미리보기 주소는 `http://127.0.0.1:4000`입니다.

이 저장소의 사이트 주소는 `https://cprtmchzh.github.io`이며 `_config.yml`의 `baseurl`은 빈 문자열을 사용합니다. GitHub Pages를 브랜치 방식으로 배포할 때는 Settings → Pages에서 `main` 브랜치의 루트를 선택합니다.

변경한 파일과 삭제한 파일을 함께 커밋하고 배포 브랜치에 푸시합니다. GitHub Pages는 저장소의 콘텐츠를 빌드하며 방문자 업로드 기능은 제공하지 않습니다.
