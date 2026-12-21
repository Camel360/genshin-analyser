"""Shared finite resources with independent expiry and explicit provenance."""
from dataclasses import dataclass


@dataclass
class Stack:
    expires:int
    source:str


class TimedPool:
    def __init__(self,cap=1000):
        self.cap=cap;self.stacks=[]

    def live(self,frame):
        self.stacks=[s for s in self.stacks if s.expires>frame]
        return len(self.stacks)

    def add(self,count,frame,duration,source,refresh_source=False):
        self.live(frame)
        if refresh_source:
            for stack in self.stacks:
                if stack.source==source:stack.expires=frame+duration
        accepted=min(count,self.cap-len(self.stacks))
        self.stacks += [Stack(frame+duration,source) for _ in range(accepted)]
        return accepted

    def consume(self,count,frame):
        self.live(frame)
        if count>len(self.stacks):return False
        self.stacks.sort(key=lambda s:s.expires)
        del self.stacks[:count]
        return True

    def clear(self,source=None):
        self.stacks=[] if source is None else [s for s in self.stacks if s.source!=source]
