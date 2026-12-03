# Async Task Worker

[![Build Status](https://github.com/descoped/async-task-worker/actions/workflows/build-test.yml/badge.svg)](https://github.com/descoped/async-task-worker/actions/workflows/build-test.yml)
[![Coverage](https://codecov.io/gh/descoped/async-task-worker/branch/master/graph/badge.svg)](https://codecov.io/gh/descoped/async-task-worker)
[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Release](https://img.shields.io/github/v/release/descoped/async-task-worker)](https://github.com/descoped/async-task-worker/releases)
[![PyPI - Version](https://img.shields.io/pypi/v/async-task-worker?color=blue)](https://pypi.org/project/async-task-worker/)

A robust asynchronous task worker system for Python applications with built-in caching support. This library provides a flexible framework for executing and managing background tasks with features like priority scheduling, progress tracking, and result caching.

## Installation

```bash
pip install async-task-worker
# or
uv add async-task-worker
```

Optional features are installed as extras:

| Extra   | Adds                                            | Installs  |
|---------|-------------------------------------------------|-----------|
| `api`   | FastAPI router (`create_task_worker_router`)    | fastapi   |
| `redis` | Redis cache adapter (`RedisCacheAdapter`)       | redis     |
| `sse`   | Server-Sent Events client (`async_events.SSEClient`) | httpx |
| `all`   | All of the above                                |           |

```bash
pip install "async-task-worker[all]"
```

Requires Python 3.11 or newer (supports 3.11 to 3.15).

## Features

- **Asynchronous Execution**: Built on Python's asyncio for efficient concurrent task processing
- **Priority Queuing**: Tasks can be assigned priorities for execution order control
- **Task Tracking**: Comprehensive status monitoring and progress reporting
- **Cancellation Support**: Ability to cancel running or pending tasks
- **Result Caching**: Optional caching system with time-to-live (TTL) and size limits
- **Progress Reporting**: Built-in callback mechanism for task progress updates
- **Flexible Design**: Customizable cache adapters and task registration
- **Concurrent Task Processing**: Run multiple asynchronous tasks concurrently
- **Status Tracking**: Monitor task status, progress, and results
- **Task Registry**: Register task handlers by type
- **Worker Pool Architecture**: Decoupled worker pool implementation for improved flexibility
- **API Integration**: Ready-to-use FastAPI router for task management
- **Modular Structure**: Clean, consistent module organization with a logical structure


## Sequence Diagrams

- [Task Registry Sequence Diagram](https://github.com/descoped/async-task-worker/blob/master/docs/Task%20Registry%20Sequence%20Diagram.mmd)
- [AsyncTaskWorker Sequence Diagram](https://github.com/descoped/async-task-worker/blob/master/docs/AsyncTaskWorker%20Sequence%20Diagram.mmd)
- [Task Cache Sequence Diagram](https://github.com/descoped/async-task-worker/blob/master/docs/Task%20Cache%20Sequence%20Diagram.mmd)
- [Task Worker API Sequence Diagram](https://github.com/descoped/async-task-worker/blob/master/docs/Task%20Worker%20API%20Sequence%20Diagram.mmd)
- [AsyncTaskWorker Class Diagram](https://github.com/descoped/async-task-worker/blob/master/docs/AsyncTaskWorker%20Class%20Diagram.mmd)
- [EventManager Sequence Diagram](https://github.com/descoped/async-task-worker/blob/master/docs/EventManager%20Sequence%20Diagram.mmd)


## How It Works

### Task Worker Architecture

The system follows a modular, decoupled design:

1. **AsyncTaskWorker**: Main coordinator that integrates all components
2. **WorkerPool**: Handles worker lifecycle and task execution processing
3. **TaskQueue**: Manages prioritized task queuing and retrieval
4. **TaskExecutor**: Executes individual tasks with timeout and caching
5. **Task registry** (`async_task_worker.registry`): Module-level functions (`task`, `register_task`, `get_task_function`, `get_all_task_types`) over one global registry of task handlers
6. **AsyncCacheAdapter**: Provides integration with the async_cache package for efficient result caching

The workflow proceeds as follows:

1. When you add a task via `AsyncTaskWorker.add_task()`, it's placed in a priority queue
2. Worker coroutines from the `WorkerPool` pick tasks from the queue based on priority
3. The `TaskExecutor` executes the task function and captures results or errors
4. Task status and progress are tracked in a `TaskInfo` object maintained by the `AsyncTaskWorker`
5. Progress reported through the task's `progress_callback` updates `TaskInfo.progress` while the task runs
6. Results can optionally be cached for future reuse

```python
import asyncio
from async_task_worker import AsyncTaskWorker


async def main():
    # Create worker with 3 concurrent workers and 60s timeout
    worker = AsyncTaskWorker(max_workers=3, task_timeout=60)
    await worker.start()

    try:
        # Use the worker...
        pass
    finally:
        # Graceful shutdown
        await worker.stop()


asyncio.run(main())
```

## Quick Start

```python
import asyncio
from async_task_worker import AsyncTaskWorker, task


# Define a task with the decorator
@task("process_data")
async def process_data(data, progress_callback=None):
   total = len(data)
   result = []

   for i, item in enumerate(data):
      # Process item
      processed = item * 2
      result.append(processed)

      # Report progress (0.0 to 1.0)
      if progress_callback:
         progress_callback((i + 1) / total)

      # Simulate work
      await asyncio.sleep(0.1)

   return result


async def main():
   # Create worker with 5 concurrent workers
   worker = AsyncTaskWorker(max_workers=5)

   # Start the worker pool
   await worker.start()

   try:
      # Add a task by referencing the function directly
      task_id = await worker.add_task(
         process_data,
         [1, 2, 3, 4, 5],
         priority=0
      )

      # Monitor task progress
      while True:
         info = await worker.get_task_info(task_id)
         print(f"Progress: {info.progress * 100:.1f}%")

         if info.status not in ("pending", "running"):
            break

         await asyncio.sleep(0.5)

      # Get task result
      info = await worker.get_task_info(task_id)
      if info.status == "completed":
         print(f"Result: {info.result}")
      else:
         print(f"Task failed: {info.error}")

   finally:
      # Stop the worker pool
      await worker.stop()


if __name__ == "__main__":
   asyncio.run(main())
```

## Detailed Documentation

### Core Components

#### Task Registration and Execution

There are two ways to work with tasks:

1. **Direct Function References**: Pass the function object directly to `add_task`
2. **Task Type References**: Use the task registry with task type names

##### Method 1: Direct Function References

```python
from async_task_worker import task


# Define and register a task
@task("process_data")
async def process_data(data, progress_callback=None):
    # Task implementation
    return result


async def submit(worker, data):
    # Execute by passing the function directly
    task_id = await worker.add_task(process_data, data)
```

##### Method 2: Task Type References

```python
from async_task_worker import get_task_function, task


# Define and register a task
@task("process_data")
async def process_data(data, progress_callback=None):
   # Task implementation
   return result


async def submit(worker, data):
   # Get the function from the registry by task type name (a coroutine)
   task_func = await get_task_function("process_data")

   # Execute the task
   return await worker.add_task(task_func, data)
```

The second method is particularly useful when:
- Tasks are registered in different modules
- You want to decouple task execution from task implementation
- You're building a dynamic system where task types are determined at runtime

### Task Registry

The task registry provides a way to register and retrieve task functions by type:

```python
from async_task_worker import task, get_task_function


# Register a task function using decorator
@task("process_data")
async def process_data_task(data):
    # Process data
    return {"processed": True}


async def lookup():
    # Get a registered task function (the registry lookups are coroutines)
    task_func = await get_task_function("process_data")
    return task_func
```

### Task Functions and Progress Reporting

Task functions must be async and can accept a progress_callback:

```python
from async_task_worker import task


@task("process_items")
async def process_items(items, progress_callback=None):
    total = len(items)
    results = []

    for i, item in enumerate(items):
        # Do work
        result = await process_item(item)
        results.append(result)

        # Report progress (0.0 to 1.0)
        if progress_callback:
            progress_callback((i + 1) / total)

    return results
```

#### Task Worker Configuration

The `AsyncTaskWorker` class manages all aspects of task execution:

```python
from async_task_worker import AsyncTaskWorker

worker = AsyncTaskWorker(
    max_workers=10,              # Maximum number of concurrent tasks
    task_timeout=None,           # Default timeout for tasks in seconds (None = no timeout)
    worker_poll_interval=1.0,    # How frequently workers check for new tasks (seconds)
    cache_enabled=False,         # Whether to enable result caching
    cache_ttl=3600,              # Default cache TTL in seconds (1 hour)
    cache_max_size=1000,         # Maximum cache entries (LRU eviction)
    cache_adapter=None,          # Custom cache adapter (defaults to an in-memory AsyncCacheAdapter)
    cache_cleanup_interval=900,  # Seconds between cleanups of stale cache entry mappings (0 = disabled)
    max_queue_size=None,         # Maximum number of queued tasks (None = unbounded)
    task_retention_days=7,       # Days to keep finished tasks (None = keep forever)
    cleanup_interval=3600        # Seconds between cleanups of old finished tasks
)
```

When you pass `cache_adapter`, the `cache_enabled`, `cache_ttl`, `cache_max_size` and `cache_cleanup_interval`
arguments are not applied to it: the adapter's own `enabled`, `default_ttl`, `max_size` and `cleanup_interval` count.

#### Task Registration

The `@task` decorator registers a function in the global task registry:

```python
from async_task_worker import task


@task("unique_task_type")
async def my_task(arg1, arg2, progress_callback=None):
   """
   Task implementation.
   
   Args:
       arg1: First argument
       arg2: Second argument
       progress_callback: Optional callback for reporting progress
       
   Returns:
       The task result
   """
   # Initialization

   # Report 50% progress
   if progress_callback:
      progress_callback(0.5)

   # Perform task work

   return result
```

Key points about task functions:
- Must be **async** functions
- Can accept a `progress_callback` parameter for reporting progress
- Can return any result that will be stored in the task info
- Can raise exceptions which will be captured and reported

#### Task Status Lifecycle

Tasks go through the following states:
- **PENDING**: Task is queued but not yet running
- **RUNNING**: Task is currently executing
- **COMPLETED**: Task finished successfully
- **FAILED**: Task raised an exception
- **CANCELLED**: Task was explicitly cancelled

### Adding and Executing Tasks

When you add a task to the worker:

1. A unique task ID is generated (or you can provide one)
2. The task is added to the queue with its priority
3. A worker picks up the task when available
4. You can monitor the task's status and progress
5. When complete, you can access the result or error

```python
async def run(worker):
    # Add a task
    task_id = await worker.add_task(
        process_items,  # Task function
        ["item1", "item2", "item3"],  # Args
        priority=1,  # Lower number = higher priority
        metadata={"description": "Processing batch"}  # Optional metadata
    )

    # Check status
    task_info = await worker.get_task_info(task_id)
    print(f"Status: {task_info.status}, Progress: {task_info.progress:.0%}")

    # Get result when complete
    if task_info.status == "completed":
        result = task_info.result
```

### Task Management

#### Adding Tasks

```python
async def add_tasks(worker, my_task, arg1, arg2, val1, val2):
    # Basic usage
    task_id = await worker.add_task(my_task, arg1, arg2)

    # With all options
    task_id = await worker.add_task(
        my_task,                   # Task function or await get_task_function("task_type")
        arg1, arg2,                # Positional arguments passed to task
        kw1=val1, kw2=val2,        # Keyword arguments passed to task
        priority=0,                # Task priority (lower number = higher priority)
        task_id="custom-id",       # Custom task ID (default: auto-generated UUID)
        metadata={"key": "value"}, # Custom metadata to store with task
        timeout=30,                # Task-specific timeout in seconds
        use_cache=True,            # Whether to use cache for this task
        cache_ttl=60,              # Custom TTL for this task's cache entry
        cache_key_fn=None          # Custom cache key function (default: function name and arguments)
    )
```

#### Tracking Tasks

```python
from datetime import timedelta

from async_task_worker import TaskStatus


async def track(worker, task_id):
    # Get information about a specific task
    info = await worker.get_task_info(task_id)
    print(f"Task ID: {info.id}")
    print(f"Status: {info.status}")  # 'pending', 'running', 'completed', 'failed', 'cancelled'
    print(f"Progress: {info.progress * 100:.1f}%")
    print(f"Created: {info.created_at}")
    print(f"Started: {info.started_at}")
    print(f"Completed: {info.completed_at}")
    print(f"Result: {info.result}")  # Only for completed tasks
    print(f"Error: {info.error}")  # Only for failed tasks
    print(f"Metadata: {info.metadata}")

    # Get multiple tasks with filtering
    tasks = await worker.get_all_tasks(
       status=TaskStatus.COMPLETED,  # Filter by one status
       limit=10,  # Maximum number to return
       older_than=timedelta(hours=1)  # Filter by age
    )

    # Tasks are sorted by creation time (newest first)
    for task in tasks:
       print(f"{task.id}: {task.status}")
```

#### Task Cancellation

```python
async def cancel(worker, task_id):
    # Cancel a task (running or pending)
    cancelled = await worker.cancel_task(task_id)

    if cancelled:
        print("Task was cancelled successfully")
    else:
        print("Task could not be cancelled (not found or already finished)")
```

#### Waiting for Tasks

The worker provides ways to wait for task completion:

```python
from async_task_worker import TaskError


async def wait(worker, task_id, task_id1, task_id2):
    # Get a future that resolves when the task completes
    future = await worker.get_task_future(task_id)

    try:
        # Raises TaskError if the task fails or is cancelled
        result = await future
        print(f"Task completed with result: {result}")
    except TaskError as e:
        # A cancelled task fails with a TaskError ("Task cancelled"), not asyncio.CancelledError
        print(f"Task failed or was cancelled: {e}")

    # Wait for multiple tasks: results in the same order as the IDs.
    # Raises TimeoutError on timeout, and a TaskError if one of the tasks failed or was cancelled.
    results = await worker.wait_for_tasks([task_id1, task_id2], timeout=30)

    for task_id, result in zip([task_id1, task_id2], results):
        print(f"Task {task_id} result: {result}")

    # Wait for whichever task completes first: returns (result, task_id)
    result, first_task_id = await worker.wait_for_any_task([task_id1, task_id2], timeout=30)
```

### Context Manager Support

The worker can be used as an async context manager:

```python
from async_task_worker import AsyncTaskWorker


async def main():
    async with AsyncTaskWorker(max_workers=5) as worker:
        # Worker is automatically started
        task_id = await worker.add_task(my_task, arg1, arg2)
        # ...
        # Worker is automatically stopped at the end of context
```

### Using AsyncTaskWorker as a Daemon

To use the worker as a headless daemon in your application:

```python
import asyncio
import signal
from async_task_worker import AsyncTaskWorker, task

# Global worker
worker = None


@task("background_task")
async def background_task(data, progress_callback=None):
    # Long-running task implementation
    return {"status": "completed"}


async def start_worker():
    global worker
    worker = AsyncTaskWorker(max_workers=5)
    await worker.start()
    print("Worker started")


async def stop_worker():
    if worker:
        await worker.stop()
        print("Worker stopped")


async def main():
    # Handle signals for graceful shutdown
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(stop_worker()))

    # Start worker
    await start_worker()

    # Add tasks as needed
    task_id = await worker.add_task(background_task, {"key": "value"})

    # Keep the daemon running
    try:
        while True:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass
    finally:
        await stop_worker()


if __name__ == "__main__":
    asyncio.run(main())
```

## Caching System

### Caching Overview

The task worker includes an optional caching system that stores task results to avoid redundant computation. This can dramatically improve performance for frequently executed tasks with the same arguments.

#### How Caching Works

1. **Flexible Cache Key Generation**: By default (`default_task_cache_key_fn` in `async_task_worker.core`), the key
   is built from:
   - Task function name
   - Positional arguments
   - Keyword arguments

   The task ID is left out, so tasks calling the same function with the same arguments share one cache entry. A
   per-task `cache_key_fn` can build the key from other parts of the context instead, including the task's
   `metadata` (see [Customizable Cache Key Generation](#customizable-cache-key-generation)).

2. **Lookup Process**:
   - Before executing a task, the worker checks if the result is already in cache
   - If found and not expired, the cached result is returned immediately
   - If not found, the task is executed and the result is stored in cache

3. **Eviction Policies**:
   - **TTL (Time-To-Live)**: Entries can expire after a set time
   - **LRU (Least Recently Used)**: When the cache size limit is reached, the least recently accessed entries are removed

### Cache Configuration

#### Global Cache Settings

```python
from async_task_worker import AsyncTaskWorker

# Enable caching with default settings
worker = AsyncTaskWorker(
    cache_enabled=True,        # Enable the cache
    cache_ttl=3600,            # Default time-to-live: 1 hour (in seconds)
    cache_max_size=1000,       # Maximum number of entries
    cache_cleanup_interval=900 # Cleanup interval for stale mappings (15 min)
)

# Disable the cache (the default). Per-task use_cache=True has no effect then.
worker = AsyncTaskWorker(
    cache_enabled=False        # Globally disabled
)

# Disable automatic cleanup of stale entry ID mappings
worker = AsyncTaskWorker(
    cache_enabled=True,
    cache_cleanup_interval=0   # Disable automatic mapping cleanup
)
```

Do not confuse `cache_cleanup_interval` with `cleanup_interval`: the latter sets how often old finished tasks are
removed (see `task_retention_days`) and must be greater than 0.

#### Per-Task Cache Options

```python
async def per_task_options(worker, my_task, arg1, arg2, my_custom_key_function):
    # Override global cache settings for specific task (only when the worker's cache is enabled)
    task_id = await worker.add_task(
        my_task,
        arg1,
        arg2,
        use_cache=True,           # Use the cache for this task (the default)
        cache_ttl=120,            # Custom TTL: 2 minutes
        metadata={"version": "1.2"} # Stored with the task; also passed to cache_key_fn (the default key ignores it)
    )

    # Bypass cache for a specific task even if globally enabled
    task_id = await worker.add_task(
        my_task,
        arg1,
        arg2,
        use_cache=False           # Disable caching for this task
    )

    # Use a custom cache key function
    task_id = await worker.add_task(
        my_task,
        arg1, 
        arg2,
        use_cache=True,
        cache_key_fn=my_custom_key_function  # Custom cache key generator: context dict -> str
    )
```

### Using the Cache Adapter

AsyncTaskWorker uses `AsyncCacheAdapter` which provides a clean integration with the `async_cache` package, enabling efficient caching with flexible key generation and storage strategies:

```python
from async_task_worker import AsyncCacheAdapter, AsyncTaskWorker
from async_cache.adapters import RedisCacheAdapter

# Using Redis as a cache backend
import redis.asyncio as redis

redis_client = redis.Redis(host='localhost', port=6379, db=0)
redis_adapter = RedisCacheAdapter(client=redis_client)  # or RedisCacheAdapter(host="localhost", port=6379)

cache_adapter = AsyncCacheAdapter(
    default_ttl=3600,          # Default TTL: 1 hour
    enabled=True,              # Enable caching
    max_serialized_size=5_242_880,  # 5MB max serialized size
    validate_keys=True,        # Validate cache keys
    cleanup_interval=900,      # Cleanup every 15 minutes
    adapter=redis_adapter      # Storage backend (default: MemoryCacheAdapter(max_size))
)

# Then pass to AsyncTaskWorker. The adapter's own enabled/default_ttl settings apply;
# the worker's cache_enabled and cache_ttl arguments are not used for a given adapter.
worker = AsyncTaskWorker(
    max_workers=5,
    cache_adapter=cache_adapter
)
```

### Customizable Cache Key Generation

The caching system supports flexible, composable cache key functions for advanced caching scenarios.

#### Context Dictionary

Each cache key function receives a context dictionary containing:

```python
context = {
    "fn_name": "task_function_name",
    "args": ("arg1", "arg2"),  # Positional arguments
    "kwargs": {"key1": "value1"},  # Keyword arguments (without progress_callback)
    "entry_id": "task_function_name:<task_id>",  # Entry ID the worker records for the task
    "metadata": {"version": "1.0"}  # The task's metadata, present only if the task has any
}
```

Without a `cache_key_fn`, the worker uses `default_task_cache_key_fn`, which joins `fn_name`, `args` and `kwargs`,
e.g. `process_data:(1, 2):{'mode': 'fast'}`.

#### Basic Custom Key Function

You can create a custom key function to control exactly how cache keys are generated:

```python
def version_based_key(context):
    """Generate a cache key based on function name and version."""
    func = context["fn_name"]
    version = context.get("metadata", {}).get("version", "1.0")
    return f"{func}:v{version}"


async def add_versioned(worker, process_data, dataset):
    # Use the custom key function
    task_id = await worker.add_task(
        process_data,
        dataset,
        use_cache=True,
        metadata={"version": "2.0"},
        cache_key_fn=version_based_key
    )
```

#### Composable Cache Keys

For complex caching scenarios, you can compose multiple key functions together:

```python
from async_cache import compose_key_functions, extract_key_component

# Create component extractors
user_id = extract_key_component("kwargs.user_id")
api_version = extract_key_component("metadata.version")
func_name = extract_key_component("fn_name")

# Compose them into a single key function
composite_key = compose_key_functions(func_name, user_id, api_version)


async def add_user_data(worker, get_user_data):
    # Use the composite key function 
    task_id = await worker.add_task(
        get_user_data,
        user_id=123,
        use_cache=True,
        metadata={"version": "v2"},
        cache_key_fn=composite_key
    )
    # Will generate a key like: "get_user_data:123:v2"
```

#### Key Component Decorator

For better readability and reuse, you can use the decorator-based approach:

```python
from async_cache import key_component, compose_key_functions

# Create named components with decorators
@key_component("user")
def user_component(context):
    return str(context["kwargs"].get("user_id", "anonymous"))

@key_component("region")
def region_component(context):
    return context["kwargs"].get("region", "global")

@key_component()  # Uses function name as component name
def timestamp(context):
    return context.get("metadata", {}).get("timestamp", "0")

# Compose named components
composite_key = compose_key_functions(user_component, region_component, timestamp)


async def add_regional(worker, get_regional_data):
    # Use in a task
    task_id = await worker.add_task(
        get_regional_data,
        user_id=123,
        region="eu-west",
        use_cache=True,
        metadata={"timestamp": "2023-04-01"},
        cache_key_fn=composite_key
    )
    # Will generate a key like: "user:123:region:eu-west:timestamp:2023-04-01"
```

#### Cache Utilities

```python
async def cache_utilities(worker, my_task, arg1, arg2):
    # Bypass the cache for one task
    task_id = await worker.add_task(my_task, arg1, arg2, use_cache=False)

    # Turn the cache off and on for the whole worker. Tasks run later on a worker,
    # so the setting that counts is the one in effect when the task executes.
    worker.cache.enabled = False
    # ...
    worker.cache.enabled = True

    # Generate a composite entry ID for consistent cache access
    func_name = "my_func"  # the task function's __name__
    task_id = "b4fd93c8-57e3-4fea-bcc6-04be7499b28f"
    entry_id = worker.cache.generate_entry_id(func_name, task_id)  # "my_func:b4fd93c8-..."

    # Get cached result using the composite entry ID
    hit, result = await worker.cache.get_by_task_id(entry_id)
    if hit:
        print(f"Retrieved cached result: {result}")

    # Invalidate cache by the same entry ID
    success = await worker.cache.invalidate_by_task_id(entry_id)
    if success:
        print("Cache entry successfully invalidated")

    # Control the background cleanup task (the worker starts and stops it for you)
    await worker.cache.start_cleanup_task()  # Start periodic cleanup
    await worker.cache.stop_cleanup_task()   # Stop periodic cleanup
```

### Cache Management

```python
from async_task_worker import get_task_function


async def manage_cache(worker, my_task, arg1, arg2, my_custom_key_function):
    # Invalidate a specific cache entry
    invalidated = await worker.invalidate_cache(my_task, arg1, arg2)
    if invalidated:
       print("Cache entry was removed")

    # Invalidate using task type name
    task_func = await get_task_function("my_task_type")
    invalidated = await worker.invalidate_cache(task_func, arg1, arg2)

    # A task added with its own cache_key_fn (and metadata the key uses) is invalidated with the same ones
    invalidated = await worker.invalidate_cache(
        my_task, arg1, arg2, cache_key_fn=my_custom_key_function, metadata={"version": "1.2"}
    )

    # Clear the entire cache
    await worker.clear_cache()
```

### Cache Adapters

The `async_cache` package provides several cache adapters that can be used with AsyncTaskWorker:

1. **MemoryCacheAdapter**: In-memory LRU cache (default)
2. **RedisCacheAdapter**: Redis-backed distributed cache. Install it with `pip install "async-task-worker[redis]"`.

```python
# Using Memory Adapter (default)
from async_cache.adapters import MemoryCacheAdapter
from async_task_worker import AsyncCacheAdapter, AsyncTaskWorker

memory_adapter = MemoryCacheAdapter(max_size=10000)
cache_adapter = AsyncCacheAdapter(adapter=memory_adapter)

# Using Redis Adapter
from async_cache.adapters import RedisCacheAdapter
import redis.asyncio as redis

redis_client = redis.Redis(host='localhost', port=6379, db=0)
redis_adapter = RedisCacheAdapter(client=redis_client, key_prefix="tasks:")
# or let the adapter create the client:
# redis_adapter = RedisCacheAdapter(host="localhost", port=6379, db=0, key_prefix="tasks:")

cache_adapter = AsyncCacheAdapter(adapter=redis_adapter, default_ttl=3600)

# Pass to AsyncTaskWorker. Caching is on through the adapter (enabled=True by default);
# the worker's cache_enabled and cache_ttl arguments are not applied to a given adapter.
worker = AsyncTaskWorker(
   cache_adapter=cache_adapter
)
```

### Real-World Examples

#### Version-based Cache Invalidation

```python
# Create a cache key function that includes the user and the API version
def versioned_cache_key(context):
    func = context["fn_name"]
    user_id = context["kwargs"].get("user_id")
    version = context.get("metadata", {}).get("api_version", "v1")
    return f"{func}:{user_id}:{version}"


async def add_versioned_requests(worker, get_user_data):
    # User requests data with v1 API
    task_id1 = await worker.add_task(
        get_user_data,
        user_id=123,
        use_cache=True,
        metadata={"api_version": "v1"},
        cache_key_fn=versioned_cache_key
    )

    # Later, after API update, same data with v2 API
    # Will use a different cache key, not reusing v1 cached result
    task_id2 = await worker.add_task(
        get_user_data,
        user_id=123,
        use_cache=True,
        metadata={"api_version": "v2"},
        cache_key_fn=versioned_cache_key
    )
```

#### Multi-tenant Cache Isolation

```python
from async_cache import compose_key_functions, extract_key_component

# Create a key function that isolates cache by tenant
tenant_key = compose_key_functions(
    extract_key_component("fn_name"),
    extract_key_component("metadata.tenant_id"),
    lambda ctx: str(ctx["args"][0])  # First arg value (extract_key_component reads dict keys only)
)


async def add_tenant_tasks(worker, process_data):
    # Different tenants share same function but get isolated cache
    for tenant_id in ["tenant1", "tenant2", "tenant3"]:
        task_id = await worker.add_task(
            process_data,
            "sample_data",
            use_cache=True,
            metadata={"tenant_id": tenant_id},
            cache_key_fn=tenant_key
        )
```

### Automatic Cleanup of Stale Mappings

The cache system includes an automatic cleanup mechanism to prevent memory leaks from orphaned task ID mappings when cache entries expire through TTL:

```python
from async_task_worker import AsyncTaskWorker


async def cleanup_example(process_data, dataset):
    # Configure a worker with cleanup enabled
    worker = AsyncTaskWorker(
        cache_enabled=True,
        cache_ttl=3600,              # 1 hour cache TTL
        cache_cleanup_interval=900   # Clean up stale mappings every 15 minutes
    )
    await worker.start()

    # The sequence of events:
    # 1. Add a task with caching enabled
    task_id = await worker.add_task(
        process_data, 
        dataset,
        use_cache=True,
        cache_ttl=60               # 1 minute TTL
    )

    # 2. The task's entry ID ("process_data:<task_id>") is mapped to its cache key in entry_key_map

    # 3. After 1 minute, the cache entry expires due to TTL

    # 4. Without cleanup, the mapping would remain in memory indefinitely

    # 5. With cleanup enabled, the background task periodically checks
    #    all mappings and removes any where the cache entry is gone

    # 6. Result: No memory leaks from expired cache entries
```

The cleanup task starts automatically with the worker (unless `cache_cleanup_interval` is 0) and runs at the configured interval. It only removes mappings when the actual cache entries have expired or been removed, ensuring that all valid mappings are preserved.

## Advanced Usage

### Task Registry

The task registry provides ways to discover and lookup registered tasks:

```python
from async_task_worker import get_task_function, get_all_task_types


async def run_by_type(worker, data):
   # Get all registered task types
   task_types = await get_all_task_types()
   print(f"Available tasks: {task_types}")

   # Get a task function by type
   task_func = await get_task_function("process_data")
   if task_func:
      # Execute the task
      return await worker.add_task(task_func, data)
   else:
      print("Task type not found")
```

### Manual Task Registration

Besides the decorator, you can manually register tasks:

```python
from async_task_worker import get_task_function, register_task


async def my_task(data):
   # Task implementation
   return result


# Register the task (synchronous)
register_task("custom_task", my_task)


async def run_custom(worker, data):
   # Later, retrieve and execute
   task_func = await get_task_function("custom_task")
   return await worker.add_task(task_func, data)
```

### Progress Reporting

Tasks can report progress through the `progress_callback` parameter:

```python
import asyncio

from async_task_worker import task


@task("long_running_task")
async def long_running_task(items, progress_callback=None):
    total = len(items)
    
    for i, item in enumerate(items):
        # Process item
        
        # Report progress as a value between 0.0 and 1.0
        if progress_callback:
            progress_callback(i / total)
        
        await asyncio.sleep(0.1)
    
    # Final progress update
    if progress_callback:
        progress_callback(1.0)
        
    return "Completed"
```

The worker passes `progress_callback` only to functions that declare it (or accept `**kwargs`); values are clamped
to 0.0-1.0. Progress reaches `TaskInfo.progress` while the task runs and can be read with
`await worker.get_task_info(task_id)`. Updates are throttled by `ProgressUpdateStrategy`: one is applied when at least 0.1 s
has passed or progress moved by at least 0.02 since the last applied update, and 1.0 is always applied.
`TaskInfo.get_current_progress()` returns the latest reported value, including a throttled one. Progress is set to
1.0 when the task completes.

## Error Handling

The task worker captures exceptions raised by tasks:

```python
import asyncio

from async_task_worker import TaskStatus, task


@task("might_fail")
async def might_fail(value):
    if value < 0:
        raise ValueError("Value cannot be negative")
    return value * 2


async def run(worker):
    # Execute task that will fail
    task_id = await worker.add_task(might_fail, -5)
    await asyncio.sleep(1)  # or wait with worker.get_task_future(task_id)

    # Check the result
    info = await worker.get_task_info(task_id)
    assert info.status == TaskStatus.FAILED
    # The stored error contains the original message, e.g.
    # "Task <id>: [ErrorCategory.TASK_EXECUTION] Task execution failed: Value cannot be negative"
    assert "Value cannot be negative" in info.error
```

## API Reference

### AsyncTaskWorker

Methods marked *async* are coroutines and must be awaited. The worker is also an async context manager
(`async with AsyncTaskWorker(...) as worker:` starts and stops it).

- `__init__(max_workers=10, task_timeout=None, worker_poll_interval=1.0, cache_enabled=False, cache_ttl=3600, cache_max_size=1000, cache_adapter=None, cache_cleanup_interval=900, max_queue_size=None, task_retention_days=7, cleanup_interval=3600)`: Initialize the worker. `cache_enabled`, `cache_ttl`, `cache_max_size` and `cache_cleanup_interval` configure the default cache and are not applied to a given `cache_adapter`
- `start()` *async*: Start the worker pool and the cleanup tasks
- `stop(timeout=5.0)` *async*: Stop the worker pool
- `add_task(task_func, *args, priority=0, task_id=None, metadata=None, timeout=None, use_cache=True, cache_ttl=None, cache_key_fn=None, **kwargs)` *async*: Add a task to the queue and return its ID. `cache_key_fn` receives a context dict with `fn_name`, `args`, `kwargs`, `entry_id` and `metadata` (default: `default_task_cache_key_fn`)
- `get_task_info(task_id)` *async*: Get information about a task (`TaskInfo` or `None`)
- `get_all_tasks(status=None, limit=None, older_than=None)` *async*: Get filtered list of tasks, newest first. `status` is one `TaskStatus`
- `cancel_task(task_id)` *async*: Cancel a running or pending task
- `get_task_future(task_id)` *async*: Get a future that resolves when the task completes (raises `KeyError` for an unknown task)
- `wait_for_tasks(task_ids, timeout=None)` *async*: Wait for multiple tasks to complete; returns their results in order
- `wait_for_any_task(task_ids, timeout=None)` *async*: Wait for any of the specified tasks to complete; returns `(result, task_id)`
- `invalidate_cache(task_func, *args, cache_key_fn=None, metadata=None, **kwargs)` *async*: Invalidate a specific cache entry; pass the `cache_key_fn` and `metadata` the task was added with
- `clear_cache()` *async*: Clear all cache entries
- `get_cache()`: Get the cache adapter (also available as `worker.cache`)
- `cleanup_old_tasks()` *async*: Remove finished tasks older than `task_retention_days`; returns the number removed (also run every `cleanup_interval` seconds)

### AsyncCacheAdapter

- `__init__(default_ttl=None, enabled=True, max_serialized_size=10485760, validate_keys=False, cleanup_interval=900, max_size=1000, adapter=None)`: Initialize the cache adapter. `adapter` is the storage backend, e.g. `RedisCacheAdapter` (default: `MemoryCacheAdapter(max_size)`)
- `get(func_name, args, kwargs, cache_key_fn=None, task_id=None, metadata=None)`: Get cached result
- `set(func_name, args, kwargs, result, ttl=None, cache_key_fn=None, task_id=None, metadata=None)`: Store result in cache
- `invalidate(func_name, args, kwargs, cache_key_fn=None, task_id=None, metadata=None)`: Invalidate specific cache entry
- `generate_entry_id(func_name, task_id)`: Generate a composite entry ID for cache operations
- `get_by_task_id(task_id)`: Get cached result by entry ID (from `generate_entry_id`); returns `(hit, result)`
- `invalidate_by_task_id(task_id)`: Invalidate cache entry by entry ID (from `generate_entry_id`)
- `clear()`: Clear the entire cache
- `start_cleanup_task()`: Start the periodic cleanup task
- `stop_cleanup_task()`: Stop the periodic cleanup task
- `enabled`: Property to get/set if cache is enabled
- `default_ttl`: Property to get/set default TTL
- `cleanup_interval`: Property to get/set cleanup interval

### WorkerPool

- `__init__(task_queue, task_executor, max_workers=10, worker_poll_interval=1.0, on_task_start=None, on_task_complete=None, on_task_failed=None, on_task_cancelled=None, log_idle_workers=False, on_task_progress=None)`: Initialize the worker pool. The `on_task_*` status callbacks are coroutines; `on_task_progress(task_id, progress)` is a plain function
- `start()` *async*: Start the worker pool
- `stop(timeout=5.0)` *async*: Stop the worker pool gracefully
- `cancel_running_task(task_id)` *async*: Cancel a task that is currently running in a worker
- `active_tasks_count`: Property with the number of tasks currently running
- `worker_count`: Property with the number of workers

### Task Registry

Module-level functions in `async_task_worker.registry`, also exported from `async_task_worker`:

- `@task(task_type)`: Decorator to register a task function
- `register_task(task_type, task_func)`: Manually register a task function
- `get_task_function(task_type)` *async*: Get the function for a task type (`None` if not registered)
- `get_all_task_types()` *async*: Get all registered task types

### API Router

- `create_task_worker_router(worker, prefix="", tags=None)`: Create a FastAPI router for task management (import from `async_task_worker.api`)

## API Router - Control API for Task Worker (optional)

The AsyncTaskWorker library includes a FastAPI router that you can integrate into your existing FastAPI applications to expose the task worker functionality via a RESTful API.

### Install requirement

```bash
pip install "async-task-worker[api]"
```

### Quick Start

```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
from async_task_worker import AsyncTaskWorker
from async_task_worker.api import create_task_worker_router

# Create task worker
worker = AsyncTaskWorker(max_workers=10, cache_enabled=True)


# Define application lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
   await worker.start()  # Start worker when app starts
   yield
   await worker.stop()  # Stop worker when app shuts down


# Create FastAPI app with lifespan
app = FastAPI(lifespan=lifespan)

# Create and include the task worker router
app.include_router(create_task_worker_router(worker))
```

### Router Customization

You can customize the router with the following options:

```python
from async_task_worker import AsyncTaskWorker
from async_task_worker.api import create_task_worker_router

worker = AsyncTaskWorker()

task_router = create_task_worker_router(
    worker,
    prefix="/api/v1",  # Add a URL prefix to all routes
    tags=["background-tasks"]  # Custom OpenAPI documentation tags
)
```

### Available Endpoints

The router provides the following endpoints:

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| POST | `/tasks` | Submit a new task for execution | 201, `TaskResponse` |
| GET | `/tasks/{task_id}` | Get status and results of a specific task | 200, `TaskResponse` |
| DELETE | `/tasks/{task_id}` | Cancel a running or pending task (no-op for a finished task) | 204, no body |
| GET | `/tasks` | List tasks with optional filtering, newest first | 200, `{"tasks": [TaskResponse, ...], "count": n}` |
| GET | `/types` | Get a list of all registered task types | 200, `{"task_types": [...]}` |
| GET | `/health` | Check the health of the task worker service | 200, `{"status": "ok" or "stopped", "worker_count": n, "queue_size": n}` |

`GET /tasks` takes the query parameters `task_status` (one of `pending`, `running`, `completed`, `failed`,
`cancelled`), `limit` (1-100, default 50) and `older_than_minutes` (only tasks created more than that many minutes
ago).

`POST /tasks` takes a JSON body with `task_type` (required), `params` (keyword arguments for the task function),
`priority` (default 0), `task_id`, `metadata`, `timeout`, `use_cache` (default `true`) and `cache_ttl`. The task type
is added to the task's metadata as `task_type`.

`TaskResponse` has the fields `id`, `status`, `progress`, `metadata`, `result`, `error` and `from_cache`.

Errors are returned with a `detail` object (`message`, `error_type`, and when known `category`, `task_id`,
`is_retryable`): an unknown task type gives 400, an unknown task ID 404.

### Example: Submitting a Task

```python
import httpx

async def submit_task():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/tasks",
            json={
                "task_type": "process_data",
                "params": {
                    "data_id": "123",
                    "options": {"normalize": True}
                },
                "priority": 1
            }
        )
        
        task_data = response.json()
        task_id = task_data["id"]
        return task_id
```

### Example: Checking Task Status

```python
async def check_task(task_id):
    async with httpx.AsyncClient() as client:
        response = await client.get(f"http://localhost:8000/tasks/{task_id}")
        
        if response.status_code == 200:
            task_data = response.json()
            status = task_data["status"]
            
            if status == "completed":
                return task_data["result"]
            elif status == "failed":
                raise RuntimeError(f"Task failed: {task_data['error']}")
            else:
                return f"Task is {status} ({task_data['progress']*100:.1f}% complete)"
```

### Example: Reading Result from Cache by Task ID

```python
async def get_cached_result(task_worker, func_name, task_id):
    # Generate the composite entry ID for cache lookup
    entry_id = task_worker.cache.generate_entry_id(func_name, task_id)
    
    # Try to get result directly from cache using the entry_id
    hit, result = await task_worker.cache.get_by_task_id(entry_id)
    
    if hit:
        print(f"Retrieved from cache: {result}")
        return result
    else:
        print(f"No cached result found for function {func_name}, task {task_id}")
        # Fall back to retrieving via task info
        info = await task_worker.get_task_info(task_id)
        return info.result if info else None
```

## Event System Integration

The async_task_worker library can be integrated with the `async_events` package to build a reactive system where events about tasks are published to subscribers. The worker does not publish events by itself: nothing in `async_task_worker` uses `async_events`. Events exist only when your code calls `event_manager.publish_event(...)`, for example inside a task function or in a monitor that polls the worker, as shown below. This enables building event-driven architectures with real-time notifications and monitoring.

### Features

- **Event-driven Architecture**: Publish events from your tasks, or from code that watches the worker, and let subscribers react to them
- **Real-time Notifications**: Subscribers receive an event as soon as it is published
- **Filtered Event Streams**: Subscribe to events for one group (`group_id`); an event goes only to the subscribers of its group
- **Historical Event Access**: Query recent events (kept for `result_ttl` seconds, 300 by default) even after they occurred
- **Server-Sent Events Support**: Serve events to browsers as SSE, and consume an SSE stream in Python with `SSEClient`

### Getting Started with Events

`event_manager` is a shared `EventManager` instance. `subscribe(group_id)` returns `(subscriber_id, queue)`: read
events with `await queue.get()` and call `unsubscribe(subscriber_id)` when done. A subscriber gets only the events
published after it subscribed (use `get_recent_events` for earlier ones). `publish_event` publishes each `event_id`
once and skips an ID it has seen before, so give every event a unique ID.

```python
import asyncio
import time

from async_events import event_manager
from async_task_worker import TaskStatus, task


# The worker publishes no events, so watch it and publish task state changes yourself
async def monitor_worker(worker):
    while True:
        for task_info in await worker.get_all_tasks():
            # Publish each finished task once
            if task_info.is_terminal_state() and not event_manager.is_processed(task_info.id):
                # Build event data based on task state
                event_data = {
                    "task_id": task_info.id,
                    "status": task_info.status.value,
                    "timestamp": time.time()
                }

                # Add status-specific data
                if task_info.status == TaskStatus.COMPLETED:
                    event_data["result"] = task_info.result
                elif task_info.status == TaskStatus.FAILED:
                    event_data["error"] = task_info.error

                # Get group ID from metadata or use task_id as fallback
                group_id = task_info.metadata.get("group_id", task_info.id)

                # Publish the event
                await event_manager.publish_event(
                    event_id=task_info.id,
                    group_id=group_id,
                    event_data=event_data
                )

        # Short sleep to avoid CPU spinning
        await asyncio.sleep(0.1)


async def configure_task_worker_events(worker):
    # Start the event manager and the monitoring task
    await event_manager.start()
    return asyncio.create_task(monitor_worker(worker))


# Define a task that reports progress events
@task("computation_task")
async def computation_task(data, computation_id, delay=0.5):
    """Task that reports progress via events."""
    result = {"status": "processing", "computation_id": computation_id}
    total_steps = 5

    for step in range(1, total_steps + 1):
        # Simulate work
        await asyncio.sleep(delay)

        # Publish step completion event
        await event_manager.publish_event(
            event_id=f"{computation_id}_step_{step}",
            group_id=computation_id,
            event_data={
                "computation_id": computation_id,
                "step": step,
                "total_steps": total_steps,
                "progress": step / total_steps
            }
        )

    # Update final status
    result["status"] = "completed"

    # Publish completion event
    await event_manager.publish_event(
        event_id=f"{computation_id}_completed",
        group_id=computation_id,
        event_data={
            "computation_id": computation_id,
            "status": "completed",
            "result": result
        }
    )

    return result


# Example of subscribing to events: collect events until the completion event
async def subscribe_to_task_events(computation_id, timeout=30.0):
    subscriber_id, queue = await event_manager.subscribe(computation_id)
    events = []
    try:
        async with asyncio.timeout(timeout):  # raises TimeoutError
            while True:
                event = await queue.get()
                events.append(event)
                if event.get("status") == "completed":
                    return events
    finally:
        await event_manager.unsubscribe(subscriber_id)
```

### Complete Example with Web Integration

Here's a full example showing how to integrate task events with a web application:

```python
import asyncio
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from async_events import GroupFilter, event_manager
from async_task_worker import AsyncTaskWorker, task
from async_task_worker.api import create_task_worker_router

# Create worker
worker = AsyncTaskWorker(max_workers=5)


# A task that publishes its own progress and completion events
@task("computation_task")
async def computation_task(data, computation_id, delay=0.5):
    total_steps = 5
    for step in range(1, total_steps + 1):
        await asyncio.sleep(delay)  # Simulate work
        await event_manager.publish_event(
            event_id=f"{computation_id}_step_{step}",
            group_id=computation_id,
            event_data={"computation_id": computation_id, "progress": step / total_steps}
        )

    result = {"computation_id": computation_id, "data": data}
    await event_manager.publish_event(
        event_id=f"{computation_id}_completed",
        group_id=computation_id,
        event_data={"computation_id": computation_id, "status": "completed", "result": result}
    )
    return result


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start worker and event manager
    await worker.start()
    await event_manager.start()

    yield

    # Cleanup
    await event_manager.stop()
    await worker.stop()

# Create FastAPI app
app = FastAPI(lifespan=lifespan)

# Include the task worker API
app.include_router(create_task_worker_router(worker))

# WebSocket endpoint for real-time task events
@app.websocket("/ws/tasks/{group_id}")
async def websocket_endpoint(websocket: WebSocket, group_id: str):
    await websocket.accept()
    
    # Subscribe to events for this group
    subscriber_id, queue = await event_manager.subscribe(group_id)
    
    try:
        # Get historical events first
        filter_obj = GroupFilter(group_id=group_id)
        historical_events = await event_manager.get_recent_events(filter_obj)
        
        # Send historical events
        for event in historical_events:
            await websocket.send_json(event)
        
        # Listen for new events
        while True:
            # Wait for next event
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30)
                await websocket.send_json(event)
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                await websocket.send_json({"type": "ping"})
    except Exception as e:
        print(f"WebSocket error: {str(e)}")
    finally:
        # Unsubscribe when connection closes
        await event_manager.unsubscribe(subscriber_id)

# API endpoint to start a computation task
@app.post("/computations")
async def start_computation(data: dict):
    computation_id = str(uuid.uuid4())
    
    # Add task to worker with group_id in metadata
    task_id = await worker.add_task(
        computation_task,
        data=data,
        computation_id=computation_id,
        metadata={"group_id": computation_id}
    )
    
    return {
        "computation_id": computation_id,
        "task_id": task_id,
        "websocket_url": f"/ws/tasks/{computation_id}"
    }

# Frontend JavaScript to connect to the WebSocket
"""
// Connect to the WebSocket for task events
function connectToTaskEvents(computationId) {
    const socket = new WebSocket(`ws://${window.location.host}/ws/tasks/${computationId}`);
    
    socket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        // Ignore ping messages
        if (data.type === 'ping') return;
        
        // Update UI based on event type
        if (data.status === 'completed') {
            // Show completion
            showResult(data.result);
        } else if (data.progress !== undefined) {
            // Update progress bar
            updateProgress(data.progress);
        }
    };
    
    return socket;
}

// Start a new computation and connect to its events
async function startComputation(data) {
    const response = await fetch('/computations', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    });
    
    const result = await response.json();
    
    // Connect to WebSocket for real-time updates
    const socket = connectToTaskEvents(result.computation_id);
    
    return {
        computationId: result.computation_id,
        taskId: result.task_id,
        socket: socket
    };
}
"""
```

### Advanced Event Patterns

#### Reactive Task Monitoring Dashboard

```python
import asyncio

from async_events import event_manager


async def monitor_all_tasks(worker, update_dashboard):
    """Create a real-time dashboard of all tasks. update_dashboard(event) is your own async UI update."""
    # Subscribe to the "all_tasks" group, which the monitor below publishes to
    subscriber_id, queue = await event_manager.subscribe("all_tasks")
    
    # Task to forward all task events to the dashboard
    async def forward_events():
        while True:
            event = await queue.get()
            # Update dashboard UI with event data
            await update_dashboard(event)
    
    # Poll the worker and publish its task states (the worker publishes no events itself)
    async def process_task_events():
        while True:
            tasks = await worker.get_all_tasks()
            
            for task_info in tasks:
                # Create event data from task info
                event_data = {
                    "task_id": task_info.id,
                    "status": task_info.status.value,
                    "progress": task_info.progress,
                    "created_at": task_info.created_at.isoformat(),
                    "type": task_info.metadata.get("task_type", "unknown")
                }
                
                # Publish to the dashboard group; the event ID makes it one event per task and status
                await event_manager.publish_event(
                    event_id=f"{task_info.id}_{task_info.status.value}",
                    group_id="all_tasks",  # Dashboard group
                    event_data=event_data
                )
            
            await asyncio.sleep(1)
    
    # Start both tasks
    event_task = asyncio.create_task(forward_events())
    monitor_task = asyncio.create_task(process_task_events())
    
    return event_task, monitor_task, subscriber_id
```

#### Chained Task Processing with Events

```python
import asyncio

from async_events import event_manager
from async_task_worker import task


@task("initial_processor")
async def initial_processor(data):
    result = {"id": data["id"], "value": data["value"] * 2}  # Your initial processing
    
    # Publish completion event
    await event_manager.publish_event(
        event_id=f"initial_{data['id']}",
        group_id=data["id"],
        event_data={
            "stage": "initial",
            "id": data["id"],
            "result": result
        }
    )
    
    return result

@task("secondary_processor")
async def secondary_processor(initial_result):
    # Process the result from the initial task
    final_result = {"id": initial_result["id"], "value": initial_result["value"] + 1}
    
    # Publish completion event
    await event_manager.publish_event(
        event_id=f"secondary_{initial_result['id']}",
        group_id=initial_result["id"],
        event_data={
            "stage": "secondary",
            "id": initial_result["id"],
            "result": final_result
        }
    )
    
    return final_result


async def wait_for_stage(queue, stage, timeout):
    """Wait for the event of one stage; raises TimeoutError."""
    async with asyncio.timeout(timeout):
        while True:
            event = await queue.get()
            if event.get("stage") == stage:
                return event


# Event-driven task chain
async def process_data_chain(worker, data):
    data_id = data["id"]
    
    # Subscribe before starting, so no event is missed
    subscriber_id, queue = await event_manager.subscribe(data_id)
    try:
        # Start initial processing
        await worker.add_task(
            initial_processor,
            data=data,
            metadata={"group_id": data_id}
        )
        
        # Wait for initial processing event
        initial_event = await wait_for_stage(queue, "initial", timeout=30.0)
        
        # Start secondary processing with the result from the initial task
        await worker.add_task(
            secondary_processor,
            initial_result=initial_event["result"],
            metadata={"group_id": data_id}
        )
        
        # Wait for secondary processing event
        secondary_event = await wait_for_stage(queue, "secondary", timeout=30.0)
        
        return secondary_event["result"]
    finally:
        await event_manager.unsubscribe(subscriber_id)
```

### Server-Sent Events (SSE) Integration

For web applications, you can stream task events to browsers as Server-Sent Events from a FastAPI endpoint:

```python
import asyncio
import json

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from async_events import event_manager

app = FastAPI()

@app.get("/events/{task_id}")
async def event_stream(request: Request, task_id: str):
    async def generate_events():
        # Subscribe to events for this task
        subscriber_id, queue = await event_manager.subscribe(task_id)
        
        try:
            # Send an initial event
            yield "event: connected\ndata: {\"task_id\":\"" + task_id + "\"}\n\n"
            
            # Stream events until client disconnects
            while True:
                if await request.is_disconnected():
                    break
                
                try:
                    # Wait for next event with timeout for keep-alive
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    
                    # Format as SSE
                    event_name = event.get("status", "update")
                    event_data = json.dumps(event)
                    yield f"event: {event_name}\ndata: {event_data}\n\n"
                except asyncio.TimeoutError:
                    # Send keep-alive comment
                    yield ": ping\n\n"
        finally:
            # Unsubscribe when client disconnects
            await event_manager.unsubscribe(subscriber_id)
    
    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream"
    )
```

### Consuming an SSE Stream with SSEClient

`SSEClient` is an httpx-based client that consumes a Server-Sent Events stream, such as the endpoint above, from
Python (for example in tests or another service). It does not serve events. It needs the `sse` extra:

```bash
pip install "async-task-worker[sse]"
```

```python
from async_events import SSEClient


async def follow_task_events(task_id):
    client = SSEClient(
        f"http://localhost:8000/events/{task_id}",
        headers=None,  # Extra request headers
        event_callback=lambda event_type, data: print(event_type, data),  # Optional, called for each event
        timeout=60,  # httpx timeout in seconds
    )
    await client.start()  # Connects in a background task and reconnects after connection errors
    try:
        # Wait for a given event type (returns None on timeout)
        completed = await client.wait_for_event("completed", timeout=30.0)
        if completed:
            print(f"Task completed: {completed['data']}")

        print(f"{len(client.get_events())} events received, running: {client.is_running}")
    finally:
        await client.stop()
```

Each event is a dict `{"event": <event type>, "data": <parsed JSON>, "id": <event id or None>}`; events whose data is
not JSON are skipped. `await client.get_event(timeout)` returns the next event from the queue (or `None` on timeout),
`get_events()` returns all events received so far, and `wait_for_event(event_type, timeout=30.0)` returns the first
event of that type, including one already received.

### Configuration Options

The event system provides several configuration options:

```python
from async_events import EventManager


async def run_with_own_event_manager():
    # Create event manager with custom settings (the shared event_manager uses result_ttl=300)
    custom_event_manager = EventManager(
        result_ttl=1800,  # Keep events in memory for 30 minutes
    )

    # Start the event manager
    await custom_event_manager.start()

    # Clean up when done
    await custom_event_manager.stop()
```

By publishing events from your tasks, or from a monitor that polls the worker, you can build real-time dashboards, notification systems, and event-driven processing chains that react immediately to task state changes.


## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

### Development

```bash
git clone https://github.com/descoped/async-task-worker.git
cd async-task-worker
uv sync --all-groups              # creates .venv with all extras, dev and test tools

uv run pytest                     # run the tests
uv run ruff check .               # lint
uv run ruff format .              # format
```

CI runs ruff and the tests on Python 3.11 and 3.15, the oldest and newest supported versions, for every pull request
and every push to `master`.

### Releasing

Releases are published to PyPI by the `Release to PyPI` workflow, started by hand with the version to release. It
tests, builds, publishes to PyPI and then creates the `vX.Y.Z` tag and GitHub release. See
[.github/RELEASE.md](.github/RELEASE.md).
