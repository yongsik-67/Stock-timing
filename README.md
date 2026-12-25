# 주식 매매 타이밍 대시보드

포트폴리오 23종목의 일봉·주봉 차트와 4관점 점수표(추세·평균회귀·리스크·모멘텀), 매크로 지표를 보여 주는 정적 웹앱입니다.

- `index.html` — 화면 전체 (단일 파일)
- `stock-data/snapshot.json` — 시세·차트·점수 데이터 (30분마다 갱신 대상)
- `scripts/update_data.py` — 데이터 갱신 스크립트 (Yahoo Finance + alternative.me 공포탐욕지수)
- `manifest.json`, `icon.svg` — Android Chrome "홈 화면에 추가"용 설정

## 자동 갱신 켜기 (2분)

`.github/workflows/update.yml` 워크플로 파일은 자동으로 올리지 못해 `workflow-update.yml`로 루트에 두었습니다.

1. GitHub 저장소 화면에서 **Add file → Create new file** 클릭
2. 파일 이름: `.github/workflows/update.yml`
3. 이 저장소의 `workflow-update.yml` 내용을 전체 복사해 붙여넣기
4. **Commit changes** 클릭 → 이후 30분마다 `stock-data/snapshot.json` 자동 갱신

## GitHub Pages 켜기

**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: main, 폴더 `/ (root)` → Save**
