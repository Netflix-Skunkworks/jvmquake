# Copyright 2019 Netflix, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import time

from pathlib import Path

from environment import agent_path
from environment import assert_files
from environment import JAVA_MAJOR_VERSION
from environment import CHECK_CORES
from environment import class_path
from environment import cleanup
from environment import core_ulimit
from environment import java_cmd


def test_jvmquake_cms_slow_death_oom():
    """
    Executes a program which over time does way more GC than actual execution
    We use the zero option to indicate to jvmquake to trigger a java level
    OOM and cause a heap dump.
    """
    if JAVA_MAJOR_VERSION >= 14:
        print(f"CMS is not available on {JAVA_MAJOR_VERSION} >= 14")
        return
    elif JAVA_MAJOR_VERSION > 8:
        cms_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=75',
            '-XX:+PrintGCDetails',
            '-Xlog:gc:gclog',
            agent_path + "=1,1,0",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    else:
        cms_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseParNewGC',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=75',
            '-XX:+PrintGCDetails',
            '-XX:+PrintGCDateStamps',
            '-XX:+PrintGCApplicationConcurrentTime',
            '-XX:+PrintGCApplicationStoppedTime',
            '-Xloggc:gclog',
            agent_path + "=1,1,0",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    print("Executing Complex CMS Slow Death OOM")
    print("[{0}]".format(cms_slow_death))
    with cms_slow_death.bgrun(retcode=-9, timeout=30) as proc:
        pid = proc.pid

    heapdump_path = Path.cwd().joinpath("java_pid{0}.hprof".format(pid))
    gclog_path = Path.cwd().joinpath('gclog')

    files = (heapdump_path, gclog_path)
    try:
        assert_files(*files)
    finally:
        cleanup(*files)


def test_jvmquake_g1_slow_death_oom(tmp_path):
    """
    Executes a program which over time does way more GC than actual execution
    We use the zero option to indicate to jvmquake to trigger a java level
    OOM and cause a heap dump.
    """
    if JAVA_MAJOR_VERSION > 8:
        g1_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseG1GC',
            '-Xlog:gc*',
            '-Xlog:gc:gclog',
            agent_path + "=1,1,0",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    else:
        g1_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseG1GC',
            '-XX:+PrintGCDetails',
            '-XX:+PrintGCDateStamps',
            '-XX:+PrintGCApplicationConcurrentTime',
            '-XX:+PrintGCApplicationStoppedTime',
            '-Xloggc:gclog',
            agent_path + "=1,1,0",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    print("Executing Complex G1GC Slow Death OOM")
    print("[{0}]".format(g1_slow_death))
    agent_log = tmp_path / 'jvmquake.log'
    with agent_log.open('w') as stderr:
        with g1_slow_death.bgrun(retcode=-9, timeout=30, stderr=stderr) as proc:
            pid = proc.pid

    heapdump_path = Path.cwd().joinpath("java_pid{0}.hprof".format(pid))
    gclog_path = Path.cwd().joinpath('gclog')

    files = (heapdump_path, gclog_path)
    try:
        assert_files(*files)
        assert 'Excessive GC: notifying killer thread' in agent_log.read_text()
    finally:
        cleanup(*files)


def test_jvmquake_zgc_slow_death_oom():
    """
    Executes a program which over time does way more GC than actual execution
    We use the zero option to indicate to jvmquake to trigger a java level
    OOM and cause a heap dump.
    """
    if JAVA_MAJOR_VERSION < 15:
        print(f"ZGC is not available on {JAVA_MAJOR_VERSION} < 14")
        return

    if JAVA_MAJOR_VERSION >= 21:
        zgc_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseZGC',
            '-XX:+ZGenerational',
            '-Xlog:safepoint',
            '-Xlog:gc*',
            '-Xlog:::time,level,tags',
            '-Xlog:gc:gclog',
            agent_path + "=1,1,0",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    else:
        zgc_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseZGC',
            '-Xlog:safepoint',
            '-Xlog:gc*',
            '-Xlog:::time,level,tags',
            '-Xlog:gc:gclog',
            agent_path + "=1,1,0",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    print("Executing Complex ZGC Slow Death OOM")
    print("[{0}]".format(zgc_slow_death))
    with zgc_slow_death .bgrun(retcode=-9, timeout=30) as proc:
        pid = proc.pid

    heapdump_path = Path.cwd().joinpath("java_pid{0}.hprof".format(pid))
    gclog_path = Path.cwd().joinpath('gclog')

    files = (heapdump_path, gclog_path)
    try:
        assert_files(*files)
    finally:
        cleanup(*files)




def test_jvmquake_cms_slow_death_core(core_ulimit):
    """
    Executes a program which over time does way more GC than actual execution
    """
    if JAVA_MAJOR_VERSION >= 14:
        print(f"CMS is not available on {JAVA_MAJOR_VERSION} >= 14")
        return
    elif JAVA_MAJOR_VERSION > 8:
        cms_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=75',
            '-XX:+PrintGCDetails',
            '-Xlog:gc:gclog',
            agent_path + "=1,1,6",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    else:
        cms_slow_death = java_cmd[
            '-Xmx100m',
            '-XX:+HeapDumpOnOutOfMemoryError',
            '-XX:+UseParNewGC',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=75',
            '-XX:+PrintGCDetails',
            '-XX:+PrintGCDateStamps',
            '-XX:+PrintGCApplicationConcurrentTime',
            '-XX:+PrintGCApplicationStoppedTime',
            '-Xloggc:gclog',
            agent_path + "=1,1,6",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    print("Executing Complex CMS Slow Death OOM")
    print("[{0}]".format(cms_slow_death))
    with cms_slow_death.bgrun(retcode=-6, timeout=30) as proc:
        pid = proc.pid

    heapdump_path = Path.cwd().joinpath("java_pid{0}.hprof".format(pid))
    gclog_path = Path.cwd().joinpath('gclog')
    core_path = Path.cwd().joinpath('core')

    files = [gclog_path]
    # So ... core files are apparently super annoying to reliably generate
    # in Docker (or really on any system you don't control the value of
    # /proc/sys/kernel/core_pattern ) So we don't check it by default
    # set the CHECK_CORES env variable to test this too
    if CHECK_CORES:
        files.append(core_path)

    try:
        assert_files(*files)
        assert not heapdump_path.is_file()
    finally:
        cleanup(*files)


def test_jvmquake_cms_touch_warning():
    """
    Executes a program which over time does way more GC than actual execution
    Then test that jvmquake correctly touches the correct file
    """
    jvmquake_warn_path = Path('/tmp/jvmquake_warn_gc')
    files = [jvmquake_warn_path]
    cleanup(*files)

    start_time = time.time()

    if JAVA_MAJOR_VERSION >= 14:
        print(f"CMS is not available on {JAVA_MAJOR_VERSION} >= 14")
        return
    elif JAVA_MAJOR_VERSION > 8:
        cms_slow_death_warn_only = java_cmd[
            '-Xmx100m',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=70',
            agent_path + "=3,1,9,warn=1",
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    else:
        cms_slow_death_warn_only = java_cmd[
            '-Xmx100m',
            '-XX:+UseParNewGC',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=70',
            agent_path + "=3,1,9,warn=1",
            '-cp', class_path,
            'SlowDeathOOM'
        ]

    print("Executing Complex CMS Slow Death OOM")
    print("[{0}]".format(cms_slow_death_warn_only))
    with cms_slow_death_warn_only.bgrun(retcode=-9, timeout=30) as proc:
        pid = proc.pid

    print("Ran pid {}".format(pid))
    try:
        assert_files(*files)
        mtime = os.path.getmtime(str(jvmquake_warn_path))
        assert mtime > (start_time + 1)
    finally:
        cleanup(*files)


def test_jvmquake_cms_touch_warning_custom_path():
    """
    Executes a program which over time does way more GC than actual execution
    Then test that jvmquake correctly touches the correct file
    """
    jvmquake_warn_path = Path('/tmp/jvmquake_custom_path')
    files = [jvmquake_warn_path]
    cleanup(*files)

    start_time = time.time()

    if JAVA_MAJOR_VERSION >= 14:
        print(f"CMS is not available on {JAVA_MAJOR_VERSION} >= 14")
        return
    if JAVA_MAJOR_VERSION > 8:
        cms_slow_death_warn_only = java_cmd[
            '-Xmx100m',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=70',
            agent_path + "=5,1,9,warn=2,touch=" + str(jvmquake_warn_path),
            '-cp', class_path,
            'SlowDeathOOM'
        ]
    else:
        cms_slow_death_warn_only = java_cmd[
            '-Xmx100m',
            '-XX:+UseParNewGC',
            '-XX:+UseConcMarkSweepGC',
            '-XX:CMSInitiatingOccupancyFraction=70',
            agent_path + "=5,1,9,warn=2,touch=" + str(jvmquake_warn_path),
            '-cp', class_path,
            'SlowDeathOOM'
        ]

    print("Executing Complex CMS Slow Death OOM")
    print("[{0}]".format(cms_slow_death_warn_only))
    with cms_slow_death_warn_only.bgrun(retcode=-9, timeout=30) as proc:
        pid = proc.pid

    print("Ran pid {}".format(pid))
    try:
        assert_files(*files)
        mtime = os.path.getmtime(str(jvmquake_warn_path))
        assert mtime > (start_time + 2)
    finally:
        cleanup(*files)
