# 뚜민의 만들기 공방 개발 메모

이어서 개발하는 사람(그리고 Claude)이 먼저 읽는 파일이에요.

## 누가, 어떻게

- 작품을 만드는 사람은 초등학교 3학년 **뚜민**이고, 보호자가 같이 개발해요.
- 설명은 **한국어로, 초등학생이 이해할 수 있게** 쉽게 해요.
- 화면에는 만든 사람을 **"만든이 뚜민"** 하나만 표시해요. 실명, 학교, 얼굴 사진, 사는 곳은 넣지 않아요.

## 구조

- 허브: 이 레포 → GitHub Actions로 배포 → `ttumin.ahza.app` (`hub.yml`의 `domain`)
- 작품: 레포마다 깃헙 페이지 + 서브도메인 `<레포이름>.ahza.app`
  - 작품끼리 저장 데이터(localStorage)와 서비스워커가 섞이지 않게 **꼭 서브도메인을 따로 써요.**
- 작품 찾기: `hub.yml`의 `owner` 계정에서 토픽 `topic`(ttumin-hub)이 달린 공개 레포를 찾아요(템플릿·포크 제외). 그다음 `projects.yml`의 `include`를 더하고 `hide`를 빼요.
  - 레포 목록 API가 실패하면 빌드를 멈춰요(작품이 빠진 사이트를 올리지 않으려고).
- 빌드 시점: 1시간마다(매시 17분), 이 레포 push, Run workflow, 작품 레포의 `repository_dispatch`(event_type `project-updated`)
- 새 작품 레포는 `banglee33/ttumin-template`으로 만들어요. 템플릿에 허브 알림 워크플로와 약속이 들어 있어요.
- `tools/build_hub.py`가 `raw.githubusercontent.com`에서 각 작품의 `summary.md`와 그림을 읽어서 `_site/`를 만들어요.
  - 그림은 `ImageOps.exif_transpose`로 회전을 바로잡고, exif 없이 webp로 다시 저장해요(사진 위치 정보 제거).
  - 작품 하나를 못 읽으면 건너뛰고, 하나도 못 읽으면 실패로 멈춰서 기존 사이트를 지키게 해요.
  - `url`이 없으면 작품 레포의 `CNAME` → `아이디.github.io/레포` 순서로 주소를 정해요.
  - 번호(작품 1, 2, …)는 `created` 순서, 목록은 새 작품이 위예요.
  - 작품 상세 페이지마다 OG 태그(og.jpg 1200×630)가 있어서 카톡 공유 미리보기가 나와요.

## 작품 레포의 약속 (`summary.md`)

맨 위 front matter 칸: `title, version, author, created, updated, description, type(게임/서비스), status(만드는 중/완성), url, repo, thumbnail, icon, play, plan, sketches, genre, platforms, orientation, language, tags`

- 필수 파일: `summary.md`, `icon-512.png`, `thumbnail.png`(1200×630)
- 본문 첫 줄 `# 제목`은 빼고, 나머지를 "어떤 작품인가요?"에 보여줘요.
- 틀: `ttumin-template` 레포의 `summary.md`

## 디자인

- 생각: 깍두기 공책 위에 작품을 붙여 둔 스크랩북
- 모눈 종이 바탕, 연필색 글씨, 빨간펜 번호, 노란 크레파스 "하러 가기" 버튼, 마스킹테이프 붙인 사진
- 글꼴: Jua(제목) + Noto Sans KR(본문)
- 움직임은 첫 화면 제목 글자가 칸에 써지는 것 하나만 있어요. (움직임 줄이기 설정이면 꺼져요)
