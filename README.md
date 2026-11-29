# 뚜민의 만들기 공방

뚜민이 AI와 함께 만든 게임과 서비스를 한곳에 모아 보는 웹페이지예요.

**▶ 보러 가기: https://banglee.ahza.app**

## 어떻게 돌아가나요?

1. `banglee33` 계정에서 토픽 **`ttumin-hub`**가 달린 공개 레포를 모두 찾아요.
2. 레포마다 `summary.md`, 아이콘, 썸네일, 기획 그림을 읽어 와요.
3. `tools/build_hub.py`가 페이지를 만들어요. 그림 크기를 줄이고, 사진 회전을 바로잡고, 사진 정보를 지워요.
4. GitHub Actions가 만든 페이지를 깃헙 페이지로 올려요.

허브는 이럴 때 새로 만들어져요.

| 언제 | 반영까지 걸리는 시간 |
|---|---|
| 작품 레포에 올렸을 때 (작품 레포가 신호를 보내요) | 1~2분 |
| 1시간마다 (매시 17분) | 최대 1시간 |
| 이 허브 레포에 올렸을 때 | 1~2분 |
| **Actions → 허브 만들고 배포하기 → Run workflow** | 바로 |

## 처음 한 번 설정하기

1. 이 파일들을 새 레포 `banglee33/ttumin-hub`에 올려요.
2. **Settings → Pages → Build and deployment → Source**를 **GitHub Actions**로 골라요.
3. DNS에 서브도메인을 추가해요: `ttumin` CNAME → `banglee33.github.io`
4. **Settings → Pages → Custom domain**에 `ttumin.ahza.app`을 넣고 저장해요. 인증서가 준비되면 **Enforce HTTPS**를 켜요.
   (Actions로 배포할 때는 CNAME 파일 대신 이 설정을 써요.)
5. 미사일 크래프트 레포의 **About(톱니바퀴) → Topics**에 `ttumin-hub`를 추가해요.
6. **Actions** 탭에서 **Run workflow**를 한 번 눌러요.

허브 주소를 바꾸고 싶으면 `hub.yml`의 `domain`과 위 3~4번을 같이 바꿔요.

## 새 작품을 추가할 때

**`ttumin-template` 레포에서 "Use this template"으로 시작해요.** 자세한 순서는 템플릿 레포의 README에 있어요.
허브 쪽에서는 할 일이 없어요. 작품 레포에 토픽 `ttumin-hub`만 달면 돼요.

- 목록에서 잠깐 숨기기: `projects.yml`의 `hide`에 레포를 적어요. 또는 작품 레포에서 토픽을 떼요.
- 토픽 없이 보여주기: `projects.yml`의 `include`에 적어요.
- 템플릿 레포(Template repository로 설정된 레포)와 포크한 레포는 토픽이 있어도 자동으로 빠져요.

## 꼭 알아 둘 것

- **60일 규칙:** 공개 레포에서 60일 동안 아무것도 올리지 않으면, 깃헙이 "1시간마다 실행"을 자동으로 멈춰요. 멈추면 깃헙에서 메일이 와요. 그때 **Actions → 허브 만들고 배포하기 → Enable workflow**를 누르면 다시 돌아가요.
  작품 레포에서 보내는 신호로 만드는 것은 이 규칙과 상관없이 계속 돼요.
- 깃헙에서 레포 목록을 받지 못하면 빌드를 멈춰요. 작품이 빠진 사이트가 올라가지 않게 하려는 거예요. 지금 사이트는 그대로 남아요.
- 작품 하나를 읽지 못하면 그 작품만 건너뛰어요.

## 내 컴퓨터에서 미리 보기

```bash
pip install -r requirements.txt
python3 tools/build_hub.py
python3 -m http.server -d _site 8000   # http://localhost:8000
```

아직 올리지 않은 작품 폴더로 미리 보려면:

```bash
python3 tools/build_hub.py --local banglee33/새작품=../새작품
```

## 파일 구성

| 파일 | 하는 일 |
|---|---|
| `hub.yml` | 허브 이름, 주소, 소개 글, 찾을 계정과 토픽 |
| `projects.yml` | (특별할 때만) 더 보여줄 레포, 숨길 레포 |
| `tools/build_hub.py` | 작품을 찾아서 페이지 만들기 |
| `templates/` | 목록, 작품 상세, 404 페이지 틀 |
| `static/` | 디자인(`style.css`), 사이트 아이콘 |
| `.github/workflows/deploy.yml` | 자동 만들기와 배포 |

만들어진 사이트에는 `projects.json`도 있어서, 다른 곳에서 작품 목록을 가져다 쓸 수 있어요.

---

만든이 **뚜민**
