"""Pick whole exchanges for a new transcript. The caller supplies the current system message."""
from dataclasses import dataclass
from turn_budget import plan, MAX_PAIRS

@dataclass(frozen=True)
class Selection:
    chosen: tuple
    kept: tuple
    dropped: tuple
    budget: object

    def report(self):
        def numbers(items):
            return ', '.join(str(i) for i in items) or 'none'
        b = self.budget
        return (f'Included exchanges: {numbers(self.kept)}.   Left out for space: {numbers(self.dropped)}.\n'
                f'Estimated input {b.prompt:,}   /   Reply limit {b.cap:,}   /   Reserve {b.margin:,}')

def select(history, picks, system, question, window, cap):
    """Positions are one-based, always returned in conversation order."""
    if (not isinstance(history, list) or not history or len(history) % 2 or len(history) > 2*MAX_PAIRS
        or any(type(m) is not dict or set(m) != {'role','content'}
               or m['role'] != ('user','assistant')[n%2]
               or type(m['content']) is not str or not m['content'].strip()
               for n,m in enumerate(history))):
        raise ValueError('Choose a conversation with complete exchanges.')
    if (type(picks) not in (list,tuple) or
            any(type(i) is not int or not 1 <= i <= len(history)//2 for i in picks)
            or len(picks) != len(set(picks))):
        raise ValueError('Choose each existing exchange at most once.')
    if type(question) is not str or not question.strip():
        raise ValueError('Type a message for the new conversation.')
    if len(picks) >= MAX_PAIRS:
        raise ValueError('Keep at most 99 exchanges to leave room for a reply.')
    chosen=tuple(sorted(picks))
    rows=[dict(role='system', content=system)] if system else []
    for i in chosen:
        rows.extend(dict(m) for m in history[2*i-2:2*i])
    rows.append(dict(role='user',content=question))
    budget=plan(rows,window,cap)
    return Selection(chosen,chosen[budget.omitted:],chosen[:budget.omitted],budget)

def carry(history, kept):
    """Save only reviewed pairs that actually went over the wire."""
    return [dict(m) for i in kept for m in history[2*i-2:2*i]]
