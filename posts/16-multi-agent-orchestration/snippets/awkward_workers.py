"""Post 16: five awkward workers, run through the fan-out and the policies of partial_failure.py.

That script shows two workers that raise an exception, which is the easy case. Here one worker at a time misbehaves
in another way, and the lead always has the policy "retry, then degrade with a marker". Look for the rows in which
no failure is counted and no note appears: there the policy was never asked, because nothing told the lead that
something was wrong.

The last part adds one check to the worker, before its result counts: the text must not be empty, and it must be about
the document that was asked for. It turns two silent holes into failures that the policy can see. It does not judge
whether a finding is true.

The workers are scripted. No model is called, and nothing touches the network or the disk.
"""
import threading

from partial_failure import DOCS, FINDINGS, Lead, orchestrate

published = []                                       # what the workers have written to the outside world


def finding(doc):
    return f"{doc} has {FINDINGS[doc]}"


class Awkward:
    """Three documents go well. The worker on doc-3 does whatever `trouble` does."""

    def __init__(self, trouble):
        self.trouble, self.attempts = trouble, {d: 0 for d in DOCS}

    def run(self, doc):
        self.attempts[doc] += 1
        return self.trouble(doc, self.attempts[doc]) if doc == "doc-3" else finding(doc)


def crashes(doc, attempt):
    raise ConnectionError("worker process died")


def returns_nothing(doc, attempt):
    return ""


def answers_something_else(doc, attempt):
    return "Sorry, which report do you mean?"


def writes_then_times_out(doc, attempt):
    published.append(finding(doc))                   # the write has happened ...
    if attempt == 1:
        raise TimeoutError("no confirmation")        # ... and only the confirmation is lost
    return finding(doc)


class Checked(Awkward):
    """The same workers behind a check. A result that fails it is raised, so it becomes a failure like any other."""

    def run(self, doc):
        result = super().run(doc)
        if not result.strip() or doc not in result:
            raise ValueError(f"result is not about {doc}: {result!r}")
        return result


class WatchedLead(Lead):
    """The lead of partial_failure.py. It also notes how many failures reached it."""

    def synthesise(self, task, results, failures):
        self.failures_seen = len(failures)
        return super().synthesise(task, results, failures)


def show(label, worker):
    lead = WatchedLead("retry_then_degrade", worker)
    kept, _, note = orchestrate(lead, worker, "Summarise the four quarterly service reports.")
    print(f"{label:24} failures seen {lead.failures_seen}; {kept} of {len(DOCS)} counted as results; note: {note}")


def main():
    print("policy: retry, then degrade with a marker; only the worker on doc-3 misbehaves")
    show("crashes every time", Awkward(crashes))
    show("returns an empty text", Awkward(returns_nothing))
    show("answers something else", Awkward(answers_something_else))
    show("writes, then times out", Awkward(writes_then_times_out))
    print(f"{'':24} entries published for doc-3: {len(published)}")

    release = threading.Event()                      # a worker that hangs until somebody lets it go
    hung = Awkward(lambda doc, attempt: finding(doc) if release.wait() else "")
    run = threading.Thread(target=show, args=("hangs", hung))
    run.start()
    run.join(timeout=1.0)
    print(f"{'hangs':24} after 1 second the lead is {'still waiting' if run.is_alive() else 'finished'}; "
          "we let the worker go")
    release.set()
    run.join()

    print("the same results, checked before they count")
    show("returns an empty text", Checked(returns_nothing))
    show("answers something else", Checked(answers_something_else))


if __name__ == "__main__":
    main()
