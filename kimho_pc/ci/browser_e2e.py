"""Actual packaged browser dashboard test using Chromium and a real local model."""
from __future__ import annotations
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

def main():
    executable=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);url_file=root/"url.txt";app_root=root/"data"
        env={**os.environ,"KIMHO_WEB_TEST_ROOT":str(app_root),"KIMHO_WEB_TEST_URL_FILE":str(url_file)}
        models=app_root/"models"
        for name in ("llama-b13638","llama-b13638.tmp"):
            folder=models/name;folder.mkdir(parents=True)
            (folder/"keep").write_text("previous installation")
        process=subprocess.Popen([str(executable),"--web-test"],env=env)
        try:
            until=time.monotonic()+60
            while not url_file.exists() and time.monotonic()<until:
                if process.poll() is not None:raise RuntimeError(f"EXE exited {process.returncode}")
                time.sleep(.2)
            if not url_file.exists():raise RuntimeError("Browser server never started")
            url=url_file.read_text(encoding="utf-8").strip()
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                page=browser.new_page(viewport={"width":1280,"height":800})
                page.on("dialog",lambda dialog:dialog.accept())
                errors=[]
                page.on("pageerror",lambda exc:errors.append(str(exc)))
                page.goto(url)
                expect(page.locator("#status-text")).to_contain_text("질문을 보내면",timeout=20000)
                expect(page.locator("#prompt")).to_be_visible()
                expect(page.locator("#send")).to_be_visible()
                page.set_viewport_size({"width":760,"height":500})
                page.locator("#prompt").focus()
                page.keyboard.press("KeyA")
                expect(page.locator("#prompt")).to_have_value("a")
                box=page.locator("#prompt").bounding_box()
                assert box and box["y"]+box["height"]<=500, "Input clipped"
                expect(page.locator("#send")).to_be_visible()
                page.set_viewport_size({"width":1280,"height":800})
                page.locator("#prompt").fill("안녕하세요. 한국어로 안녕하세요라고 짧게 답해 주세요.")
                page.locator("#send").click()
                expect(page.locator("#live-step")).to_be_visible(timeout=30000)
                expect(page.locator("#messages .inline-progress")).to_have_count(1)
                expect(page.locator("#status-text")).to_contain_text("AI 답변 완료",timeout=330000)
                expect(page.locator("#live-step")).to_have_count(0)
                expect(page.locator("#messages .message.assistant:not(.pending) .message-body").last).to_contain_text(re.compile("[가-힣]"),timeout=10000)
                expect(page.locator("#engine")).to_contain_text("로컬 AI 연결됨")
                assert all((next(models.glob("llama-b13638-ready-*/**/llama-server.exe")).parent/name).is_file() for name in ("msvcp140.dll","vcruntime140.dll","vcruntime140_1.dll"))
                print("Packaged browser real keyboard and first-send Korean chat passed",flush=True)
                page.screenshot(path="kimho-browser-chat.png")
                page.locator("#messages .message.assistant").last.get_by_text("질문 수정",exact=True).click()
                expect(page.locator("#prompt")).to_have_value("안녕하세요. 한국어로 안녕하세요라고 짧게 답해 주세요.")
                page.locator("#prompt").fill("")
                expect(page.locator('[data-page="knowledge"],#use-notes,#note-save')).to_have_count(0)
                assert not (app_root/"knowledge.sqlite3").exists()
                page.locator("#save-chat").click()
                expect(page.locator("#saved-list .saved-open")).to_have_count(1)
                page.locator('button[data-page="chat"]').click()
                page.locator('.mode[data-mode="web"]').click()
                page.locator("#prompt").fill("Seoul")
                page.locator("#send").click()
                expect(page.locator("#status-text")).to_contain_text("공개 웹 조회 완료",timeout=180000)
                expect(page.locator(".source-card").first).to_be_visible(timeout=10000)
                print("Packaged browser public web research without personal note storage passed",flush=True)
                page.locator('button[data-page="develop"]').click()
                expect(page.locator("#area-buttons button")).to_have_count(4)
                page.locator('[data-area="scripts"]').click()
                page.locator("#source-file").select_option("scripts/verify_mp4.py")
                page.locator("#insert-goal").click()
                expect(page.locator("#goal")).to_have_value(re.compile("^scripts/verify_mp4.py"))
                page.locator("#goal").fill("")
                page.locator('[data-jump="errors"]').click()
                expect(page.locator("#error-status")).to_contain_text("대기 0건")
                expect(page.locator("#share-errors")).not_to_be_checked()
                expect(page.locator("#send-errors")).to_be_disabled()
                page.locator("#share-errors").check()
                expect(page.locator("#share-errors")).to_be_checked()
                page.wait_for_timeout(1100)
                assert (app_root/"share-errors.enabled").exists()
                page.locator("#share-errors").uncheck()
                page.wait_for_timeout(1100)
                assert not (app_root/"share-errors.enabled").exists()
                print("Packaged error queue settings and opt-out passed without sending diagnostics",flush=True)
                expect(page.locator("#auto-develop")).to_be_checked()
                page.locator("#auto-develop").uncheck()
                expect(page.locator("#status-text")).to_contain_text("검토 후 저장 모드")
                page.locator("#offline").check()
                page.locator('button[data-page="chat"]').click()
                page.locator('.mode[data-mode="chat"]').click()
                page.locator("#prompt").fill("채팅 기능개선좀 해줘")
                page.locator("#send").click()
                from zipfile import ZipFile
                with ZipFile("source-seed.zip") as seed:
                    present="로컬 저장, 원격 전송, 테스트 통과를 구분하고" in seed.read("files/kimho_pc/quality.py").decode()
                if present:
                    expect(page.locator("#status-text")).to_contain_text("최신 소스에 이미 반영됨",timeout=90000)
                    expect(page.locator("#preview-empty")).to_be_attached()
                    page.locator('button[data-page="develop"]').click()
                else:
                    expect(page.locator("#status-text")).to_contain_text("수정안 검토 필요",timeout=90000)
                    expect(page.locator("#chat-file")).to_contain_text("kimho_pc/quality.py")
                    report=page.locator("#messages .message.assistant").last
                    expect(report.locator(".message-body")).to_contain_text("기능개선 · 수정안 1건")
                    expect(report.locator(".detail-text")).to_be_hidden()
                    report.get_by_text("항목별 결과 보기").click()
                    expect(report.locator(".detail-text")).to_contain_text("quality.py")
                    print("Single inline progress and expandable chat result verified",flush=True)
                    page.locator("#apply-rule").click()
                    expect(page.locator("#apply-rule")).to_have_text("기본 답변으로 복원")
                    assert (app_root/"direct-answers.enabled").exists()
                    page.locator("#apply-rule").click()
                    expect(page.locator("#apply-rule")).to_have_text("이 PC 답변에 적용")
                    page.locator("#chat-open-review").click()
                    expect(page.locator("#diff")).to_contain_text("가능하다는 대답")
                    page.locator("#discard").click()
                    expect(page.locator("#preview-empty")).to_be_visible()
                    print("Korean chat command generated real quality.py diff, applied and reverted live answer rule",flush=True)
                page.locator("#bulk-plan").click()
                assert len(page.locator("#goal").input_value().splitlines())==14
                page.locator("#goal-file").set_input_files({"name":"goals.txt","mimeType":"text/plain","buffer":"스토리 시간 검증\n채팅 품질 개선".encode()})
                expect(page.locator("#goal-count")).to_contain_text("2 / 50건")
                page.locator("#batch-preset").click()
                assert len(page.locator("#goal").input_value().splitlines())==8
                page.locator("#goal").fill("스토리 시간 검증: ValueError 메시지 'Negative or non-finite time' → 'Time must be finite and nonnegative'")
                broken=app_root/"dev-repository.git";broken.mkdir(exist_ok=True)
                (broken/"keep").write_text("preserved")
                original_goal=page.locator("#goal").input_value()
                page.locator("#goal").fill(original_goal+"\n스토리 시간 확인")
                page.locator("#offline").check()
                page.locator("#develop-send").click()
                page.locator("#pause-batch").click(timeout=30000)
                expect(page.locator("#status-text")).to_contain_text("일시중지",timeout=240000)
                expect(page.locator("#batch-info")).to_contain_text("남은 목표 1건")
                page.locator('button[data-page="develop"]').click()
                expect(page.locator("#batch")).to_contain_text("EXE 내장 소스")
                expect(page.locator("#batch")).to_contain_text("재시작 시 복원 가능")
                assert len(list((app_root/"reviews").glob("*.json")))==1
                page.locator("#local-save").click()
                expect(page.locator("#outbox summary")).to_have_count(1,timeout=30000)
                assert not list((app_root/"reviews").glob("*.json"))
                assert len(list((app_root/"outbox").glob("*/change.patch")))==1
                page.locator("#local-check").click()
                expect(page.locator("#github-result")).to_contain_text("로컬 저장 가능 · 업로드 대기 1건",timeout=30000)
                expect(page.locator("#github-result")).to_contain_text("내장 채팅 소스 확인")
                page.locator("#outbox summary").click()
                with page.expect_download(timeout=30000) as download:
                    page.get_by_text("소스와 패치 ZIP 저장",exact=True).click()
                import zipfile
                with zipfile.ZipFile(download.value.path()) as z:
                    assert set(z.namelist())=={"video_engine/storyboard.py","base.json","change.patch"}
                    assert b"shot_at" in z.read("change.patch")
                with page.expect_download(timeout=30000) as bulk:
                    page.locator("#backup-all").click()
                with zipfile.ZipFile(bulk.value.path()) as z:
                    assert len(z.namelist())==3 and "index.json" in z.namelist() and z.testzip() is None
                print("Bulk 14-target plan, UTF-8 goal import and complete ZIP backup passed",flush=True)
                print("Packaged local diagnostics and backup passed",flush=True)
                print("Packaged offline source, AI draft and durable outbox passed",flush=True)
                expect(page.locator("#resume-batch")).to_be_enabled()
                page.locator("#clear-batch").click()
                expect(page.locator("#batch-tools")).to_be_hidden()
                expect(page.locator("#outbox summary")).to_have_count(1)
                print("Packaged batch pause and preserved outbox passed",flush=True)
                page.locator("#goal").fill(original_goal)
                page.locator("#offline").uncheck()
                expect(page.locator("#develop-send")).to_be_enabled()
                page.locator("#develop-send").click()
                expect(page.locator("#status-text")).to_contain_text("수정안 검토 필요",timeout=240000)
                page.locator('button[data-page="develop"]').click()
                expect(page.locator("#diff")).to_be_visible()
                expect(page.locator("#diff")).to_contain_text("shot_at")
                expect(page.locator("#diff")).to_contain_text("Time must be finite and nonnegative")
                expect(page.locator("#batch")).to_contain_text("math.isfinite")
                assert (broken/"keep").read_text()=="preserved" and list(app_root.glob("dev-recovered-*.git/HEAD"))
                expect(page.locator("#approve")).to_be_enabled()
                expect(page.locator("#publish-all")).to_be_enabled()
                expect(page.locator("#bundle-count")).to_contain_text("검토 1건 · 업로드 대기 1건")
                page.screenshot(path="kimho-browser-review.png")
                # Never publish generated test code to the user's repo.
                page.locator("#discard").click()
                expect(page.locator("#preview-empty")).to_be_visible()
                page.locator("#refresh-source").click()
                expect(page.locator("#source-sha")).to_contain_text("수신",timeout=120000)
                expect(page.locator("#source-log a").first).to_be_attached()
                print("Verified all four source areas, live revision and commits",flush=True)
                page.locator("#github-status").click()
                expect(page.locator("#github-result")).to_contain_text("GitHub CI · 커밋",timeout=60000)
                print("Packaged browser real GitHub retrieval AI draft approval guard and CI lookup passed",flush=True)
                page.locator('button[data-page="video"]').click()
                page.locator('.video-create[data-seconds="2"]').click()
                expect(page.locator("#video-list").get_by_role("button",name="미리보기")).to_be_visible(timeout=180000)
                page.locator("#video-list").get_by_role("button",name="미리보기").click()
                expect(page.locator("#video-player")).to_be_visible(timeout=30000)
                assert page.locator("#video-player").get_attribute("src").startswith("blob:")
                print("Packaged browser MP4 preview passed",flush=True)
                assert not errors, errors
                page.locator('button[data-page="chat"]').click()
                page.locator("#profile").select_option("quality")
                expect(page.locator("#status-text")).to_contain_text("모델 선택 완료",timeout=30000)
                page.locator("#style").select_option("detail")
                page.locator('.mode[data-mode="chat"]').click()
                page.locator("#prompt").fill("한국어로 파이썬 리스트의 길이를 구하는 len 함수 예시를 한 줄로 보여 줘.")
                page.locator("#send").click()
                expect(page.locator("#status-text")).to_contain_text("AI 답변 완료",timeout=900000)
                expect(page.locator("#messages .message.assistant .message-body").last).to_contain_text("len")
                page.locator("#messages .message.assistant").last.get_by_text("핵심 요약").click()
                assert "세 문장" in page.locator("#prompt").input_value()
                assert len(list(models.glob("llama-b13638-ready-*")))==1
                for name in ("llama-b13638","llama-b13638.tmp"):
                    assert (models/name/"keep").read_text()=="previous installation"
                print("WinError 183 recovery, preserved existing directories and reused engine after model switch passed",flush=True)
                print("Verified 4B local model download, switch, Korean coding question and follow-up controls",flush=True)
                page.locator('button[data-page="develop"]').click()
                expect(page.locator("#auto-sync")).not_to_be_checked()
                expect(page.locator("#auto-launch")).to_be_disabled()
                expect(page.locator("#outbox").get_by_text("공유 브랜치에 병합")).to_have_count(1)
                page.locator("#auto-develop").check()
                expect(page.locator("#status-text")).to_contain_text("자동 개발")
                unexpected=[]
                page.on("dialog",lambda d:unexpected.append(d.message))
                page.locator('button[data-page="chat"]').click()
                page.locator("#prompt").fill("채팅 기능개선좀 해줘")
                page.locator("#send").click()
                expect(page.locator("#status-text")).to_contain_text("자동 개발 완료 · 저장",timeout=180000)
                status=page.locator("#status-text").inner_text()
                assert "실패 0건" in status
                created="저장 1건" in status
                assert created or "중복 1건" in status
                expect(page.locator("#outbox summary")).to_have_count(1+int(created))
                assert not unexpected,unexpected
                if created:assert (app_root/"direct-answers.enabled").exists()
                assert not list((app_root/"reviews").glob("*.json"))
                print("Approval-free development in chat: public lookup, saved quality patch and active built-in rule passed",flush=True)
                page.locator("#prompt").fill("AI 엔진 상태 확인해줘")
                page.locator("#send").click()
                expect(page.locator("#status-text")).to_contain_text("AI 엔진 상태 확인 완료")
                expect(page.get_by_text("AI 엔진 정상 응답",exact=False)).to_be_visible()
                page.locator("#prompt").fill("전송 대기 목록 보여줘")
                page.locator("#send").click()
                expect(page.locator("#status-text")).to_contain_text("전송 대기 확인 완료")
                expect(page.locator("#messages .message.assistant").last).to_contain_text("전송 대기")
                sample="① 쳇팅 인식 개선 ② AI 엔진 가동률 올려줘"
                page.locator("#prompt").fill(sample)
                page.locator("#preview-command").click()
                expect(page.locator("#prompt")).to_have_value(sample)
                expect(page.locator("#status-text")).to_contain_text("인식 확인 완료")
                expect(page.locator("#messages .message.assistant").last).to_contain_text("phrasing.py")
                expect(page.locator("#messages .message.assistant").last).to_contain_text("web_app.py")
                page.locator("#quit").click()
                browser.close()
            process.wait(timeout=20)
            if process.returncode!=0:raise RuntimeError(f"EXE exited {process.returncode}")
            print("Packaged browser end-to-end self-test passed",flush=True)
        finally:
            if process.poll() is None:
                subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],check=False)
                process.wait(timeout=20)

if __name__=="__main__":main()
