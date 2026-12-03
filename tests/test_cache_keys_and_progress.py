"""
Regression tests for task cache keys, custom cache backends and progress reporting.

- Cache keys include the function name, so different functions with equal arguments never share a cached result.
- add_task(cache_key_fn=...) and invalidate_cache(cache_key_fn=..., metadata=...) use a custom key.
- AsyncCacheAdapter(adapter=...) stores results in the given backend.
- Progress reported by a running task reaches its TaskInfo.
"""

import asyncio

import pytest

from async_cache.adapters import MemoryCacheAdapter
from async_task_worker import AsyncCacheAdapter, AsyncTaskWorker


async def double(x):
    return x * 2


async def triple(x):
    return x * 3


async def versioned(x):
    return f"computed {x}"


async def result_of(worker: AsyncTaskWorker, task_id: str):
    return await asyncio.wait_for(await worker.get_task_future(task_id), timeout=2.0)


async def from_cache(worker: AsyncTaskWorker, task_id: str) -> bool:
    return (await worker.get_task_info(task_id)).from_cache


@pytest.fixture
async def cached_worker():
    worker = AsyncTaskWorker(max_workers=1, worker_poll_interval=0.01, cache_enabled=True)
    await worker.start()
    try:
        yield worker
    finally:
        await worker.stop(timeout=2.0)


async def test_cache_key_distinguishes_functions(cached_worker):
    first = await cached_worker.add_task(double, 7)
    assert await result_of(cached_worker, first) == 14

    second = await cached_worker.add_task(triple, 7)
    assert await result_of(cached_worker, second) == 21
    assert await from_cache(cached_worker, second) is False


async def test_same_function_and_args_hit_cache(cached_worker):
    first = await cached_worker.add_task(double, 7)
    assert await result_of(cached_worker, first) == 14

    second = await cached_worker.add_task(double, 7)
    assert await result_of(cached_worker, second) == 14
    assert await from_cache(cached_worker, second) is True


async def test_invalidate_cache_only_targets_given_args(cached_worker):
    for value in (7, 8):
        assert await result_of(cached_worker, await cached_worker.add_task(double, value)) == value * 2

    # Nothing is cached for double(9): no other entry of double may be invalidated
    assert await cached_worker.invalidate_cache(double, 9) is False

    again = await cached_worker.add_task(double, 7)
    assert await result_of(cached_worker, again) == 14
    assert await from_cache(cached_worker, again) is True

    assert await cached_worker.invalidate_cache(double, 7) is True
    rerun = await cached_worker.add_task(double, 7)
    assert await result_of(cached_worker, rerun) == 14
    assert await from_cache(cached_worker, rerun) is False


def version_key(context):
    return f"{context['fn_name']}:{context['metadata']['version']}"


async def test_custom_cache_key_fn(cached_worker):
    first = await cached_worker.add_task(versioned, 1, cache_key_fn=version_key, metadata={"version": "v1"})
    assert await result_of(cached_worker, first) == "computed 1"

    # The key ignores the arguments, so another argument with the same version hits the cache
    same_version = await cached_worker.add_task(versioned, 2, cache_key_fn=version_key, metadata={"version": "v1"})
    assert await result_of(cached_worker, same_version) == "computed 1"
    assert await from_cache(cached_worker, same_version) is True

    new_version = await cached_worker.add_task(versioned, 2, cache_key_fn=version_key, metadata={"version": "v2"})
    assert await result_of(cached_worker, new_version) == "computed 2"
    assert await from_cache(cached_worker, new_version) is False

    assert await cached_worker.invalidate_cache(versioned, cache_key_fn=version_key, metadata={"version": "v1"})
    rerun = await cached_worker.add_task(versioned, 3, cache_key_fn=version_key, metadata={"version": "v1"})
    assert await result_of(cached_worker, rerun) == "computed 3"
    assert await from_cache(cached_worker, rerun) is False


class RecordingAdapter(MemoryCacheAdapter):
    """A memory adapter that records the keys it stores."""

    def __init__(self):
        super().__init__(max_size=10)
        self.stored_keys = []

    async def set(self, key, value, ttl=None):
        self.stored_keys.append(key)
        return await super().set(key, value, ttl)


async def test_cache_adapter_uses_given_backend():
    backend = RecordingAdapter()
    worker = AsyncTaskWorker(
        max_workers=1,
        worker_poll_interval=0.01,
        cache_adapter=AsyncCacheAdapter(adapter=backend),
    )
    async with worker:
        first = await worker.add_task(double, 5)
        assert await result_of(worker, first) == 10
        second = await worker.add_task(double, 5)
        assert await result_of(worker, second) == 10
        assert await from_cache(worker, second) is True

    assert len(backend.stored_keys) == 1
    assert backend.stored_keys[0].startswith("double:")


async def test_progress_reaches_task_info():
    reported = asyncio.Event()
    release = asyncio.Event()

    async def reporting_task(progress_callback=None):
        progress_callback(0.5)
        reported.set()
        await release.wait()
        return "done"

    async with AsyncTaskWorker(max_workers=1, worker_poll_interval=0.01) as worker:
        task_id = await worker.add_task(reporting_task)
        await asyncio.wait_for(reported.wait(), timeout=2.0)

        assert (await worker.get_task_info(task_id)).progress == 0.5

        release.set()
        assert await result_of(worker, task_id) == "done"
        assert (await worker.get_task_info(task_id)).progress == 1.0
