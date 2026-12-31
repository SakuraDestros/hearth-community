"""Shared text budget. Reserve the reply before including whole history pairs."""
from dataclasses import dataclass

MAX_PAIRS = 100
MAX_INPUT = 400_000

def estimate(text):
    # Count non-ASCII conservatively. This is a guardrail, not a tokenizer.
    plain = sum(ch.isascii() for ch in text)
    return (plain + 2) // 3 + (len(text) - plain) * 2

@dataclass(frozen=True)
class Plan:
    messages: list
    prompt: int
    cap: int
    margin: int
    omitted: int

    def notice(self):
        return (f'Estimated input {self.prompt:,} + reply {self.cap:,} + reserve {self.margin}. '
                f'{self.omitted} earlier exchange(s) left out of this request. '
                'The saved transcript is unchanged.')

def plan(messages, window, cap):
    """Never split pairs or remove policy, approved context or the current question."""
    if type(window) is not int or not 512 <= window <= 262144 or type(cap) is not int or cap < 1:
        raise ValueError('Check the context size and reply limit.')
    if not messages or messages[-1]['role'] != 'user':
        raise ValueError('Missing question.')
    head = int(messages[0]['role']=='system')
    prefix, history, question = messages[:head], messages[head:-1], messages[-1:]
    if len(history)%2 or any(m['role'] != ('user','assistant')[i%2] for i,m in enumerate(history)):
        raise ValueError('Incomplete exchange in context.')
    if len(history)//2 >= MAX_PAIRS or sum(len(m['content']) for m in messages)>MAX_INPUT:
        raise ValueError('Transcript full. Save a copy, then branch or start a new chat.')
    margin = max(96, min(1024, window//20))
    def cost(m):
        return 10 + estimate(m['content'])
    used = sum(map(cost, prefix + question))
    available = window - used - margin
    if available < min(128, cap):
        raise ValueError('Current question and instructions fill this context. '
                         'Shorten them or select a larger supported window.')
    # Preserve the last completed exchange ahead of optional output space.
    recent = sum(map(cost,history[-2:]))
    if available - recent >= min(256,cap):
        available -= recent
    actual = min(cap, available)
    start = len(history)
    while start:
        pair = sum(map(cost,history[start-2:start]))
        if used + pair + actual + margin > window:
            break
        start -= 2
        used += pair
    return Plan(prefix + history[start:] + question, used, actual, margin, start//2)
