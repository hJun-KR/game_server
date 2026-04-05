# Game Server Bot

## 프로젝트 개요

기존 디스코드 봇의 잦은 연결 끊김과 불안정한 동작 문제를 해결하기 위해 개발되었습니다.
서버 환경에 최적화된 구조를 기반으로 안정성과 확장성을 동시에 고려했습니다.

---

## 기술 스택

* Python
* Discord.py
* MongoDB (pymongo)
* yt-dlp
* FFmpeg

---

## 실행 방법

### 1. 저장소 클론
``` bash
git clone <repository-url>
cd <project-folder>
```
### 2. 가상환경 생성 및 활성화

macOS / Linux
``` bash
python3 -m venv venv
source venv/bin/activate
``` 

Windows
``` bash
python -m venv venv
venv\Scripts\activate
```

### 3. 의존성 설치

``` bash
pip install -r requirements.txt
```

### 4. 환경 변수 설정

프로젝트 루트에 `.env` 파일을 생성하고 아래와 같이 작성합니다.

``` text
TOKEN=your_discord_bot_token
MONGODB=your_mongodb_connection_uri
```
### 5. 실행

``` bash
python main.py
```

---

## 명령어

모든 명령어는 접두사(`!`) 또는 슬래시(`/`) 방식으로 사용할 수 있습니다.

---

### 음악 명령어

재생

* 재생 / play / p
  음악을 재생하거나 대기열에 추가합니다.
  사용법: /재생 <url 또는 검색어>

일시정지

* 일시정지 / pause

계속재생

* 계속재생 / resume

스킵

* 스킵 / skip

정지

* 정지 / stop

루프

* 루프 / loop

셔플

* 셔플 / shuffle

볼륨

* 볼륨 / volume
  사용법: /볼륨 <1~100>

대기열

* 대기리스트 / queue

연결 해제

* 강제연결해제 / leave / quit

---

### 일반 명령어

레벨

* 레벨
  자신의 레벨과 경험치를 확인합니다.

도움말

* 도움말
  전체 명령어 목록을 확인합니다.