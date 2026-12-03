"""
Regression tests: a cancelled running task ends as CANCELLED, and get_all_tasks(limit=) keeps the newest tasks.
"""

import asyncio

import pytest

from async_task_worker import AsyncTaskWorker, TaskError, TaskStatus


async def blocking_task(started: asyncio.Event):
    started.set()
    await asyncio.sleep(10)
    return "never"


async def quick_task(value):
    return value


async def test_cancelled_running_task_stays_cancelled():
    started = asyncio.Event()
    async with AsyncTaskWorker(max_workers=1, worker_poll_interval=0.01) as worker:
        task_id = await worker.add_task(blocking_task, started)
        future = await worker.get_task_future(task_id)
        await asyncio.wait_for(started.wait(), timeout=2.0)

        assert await worker.cancel_task(task_id) is True

        with pytest.raises(TaskError):
            await asyncio.wait_for(future, timeout=2.0)

        # Let the worker pool finish its own handling of the cancellation
        for _ in range(50):
            if not worker.worker_pool.active_tasks_count:
                break
            await asyncio.sleep(0.02)
        await asyncio.sleep(0.05)

        info = await worker.get_task_info(task_id)
        assert info.status == TaskStatus.CANCELLED
        assert info.error == "Task execution cancelled"

        # The worker keeps working after a cancellation
        follow_up = await worker.add_task(quick_task, 42)
        assert await asyncio.wait_for(await worker.get_task_future(follow_up), timeout=2.0) == 42


async def test_get_all_tasks_limit_keeps_newest():
    async with AsyncTaskWorker(max_workers=2, worker_poll_interval=0.01) as worker:
        task_ids = []
        for value in range(5):
            task_ids.append(await worker.add_task(quick_task, value))
            await asyncio.sleep(0.01)  # distinct created_at
        await worker.wait_for_tasks(task_ids, timeout=2.0)

        newest_two = await worker.get_all_tasks(limit=2)
        assert [info.id for info in newest_two] == [task_ids[4], task_ids[3]]

        everything = await worker.get_all_tasks()
        assert [info.id for info in everything] == list(reversed(task_ids))
