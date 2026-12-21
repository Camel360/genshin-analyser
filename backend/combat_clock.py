"""Bounded deterministic shared combat clock. Phases are explicit model ordering."""
from dataclasses import dataclass,field
from enum import IntEnum
import heapq
from typing import Callable


class Phase(IntEnum):
    INPUT=0
    SNAPSHOT=10
    HIT=20
    AFTER_HIT=30


@dataclass(order=True)
class Task:
    frame:int
    phase:int
    sequence:int
    callback:Callable=field(compare=False,repr=False)


class CombatClock:
    def __init__(self,end_frame:int,limit:int=20000):
        if not isinstance(end_frame,int) or not 0<=end_frame<=21600:raise ValueError('Invalid observation frame.')
        self.end_frame=end_frame;self.frame=0;self.phase=-1;self._tasks=[];self._serial=0;self._executed=0;self.limit=limit

    def schedule(self,frame:int,phase:Phase,callback:Callable):
        if not isinstance(frame,int) or frame<self.frame or frame==self.frame and int(phase)<self.phase:raise ValueError('Cannot schedule an event into the combat clock past.')
        if self._serial>=self.limit:raise ValueError('Combat timeline event limit exceeded.')
        if frame>self.end_frame:return
        heapq.heappush(self._tasks,Task(frame,int(phase),self._serial,callback));self._serial+=1

    def run(self):
        while self._tasks:
            task=heapq.heappop(self._tasks);self.frame=task.frame;self.phase=task.phase
            task.callback();self._executed+=1
        return self._executed
