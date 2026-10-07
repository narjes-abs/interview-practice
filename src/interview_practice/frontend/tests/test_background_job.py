import threading
import time

from interview_practice.frontend.background.job import BackgroundJob, Jobs


def _wait(job: BackgroundJob, seconds: float = 5) -> None:
    deadline = time.monotonic() + seconds
    while not job.finished:
        assert time.monotonic() < deadline, "the job never finished"
        time.sleep(0.005)


def test_a_job_keeps_its_result_and_its_progress():
    job = BackgroundJob.launch(lambda progress: (progress("one"), progress("two"), 42)[-1])
    _wait(job)
    assert job.result == 42 and job.steps == ["one", "two"] and job.error is None
    assert job.running is False


def test_a_job_with_notes_gets_a_note_function():
    job = BackgroundJob.launch(lambda progress, note: note("careful"), with_notes=True)
    _wait(job)
    assert job.notes == ["careful"]


def test_a_failing_job_keeps_the_error_for_the_page():
    def fail(progress):
        raise ValueError("no luck")

    job = BackgroundJob.launch(fail)
    _wait(job)
    assert isinstance(job.error, ValueError) and job.result is None and job.finished


def test_jobs_are_kept_by_key_and_carry_their_context():
    jobs = Jobs()
    a = jobs.launch(lambda progress: "a", key="interview-1", context="first Answer")
    b = jobs.launch(lambda progress: "b", key="interview-2")
    _wait(a), _wait(b)
    assert jobs.get("interview-1") is a and a.context == "first Answer"
    assert jobs.get("interview-2") is b and jobs.get("interview-3") is None


def test_a_running_job_is_not_started_twice_but_a_finished_one_is_replaced():
    jobs = Jobs()
    release, started = threading.Event(), []

    def slow(progress):
        started.append(1)
        assert release.wait(5)

    first = jobs.launch(slow)
    again = jobs.launch(slow)
    assert again is first
    release.set()
    _wait(first)
    assert len(started) == 1
    assert jobs.launch(lambda progress: "next") is not first


def test_clear_forgets_a_job():
    jobs = Jobs()
    _wait(jobs.launch(lambda progress: None))
    jobs.clear()
    assert jobs.get() is None
