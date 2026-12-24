"""What a hosted runtime adds to the token bill, and from how many runs a harness of your own is cheaper.

Prices from the vendors' pages, checked on 24 December 2026:
  Claude Managed Agents: 0.08 dollars per session-hour, counted only while the session is `running`. Tokens are extra.
  Amazon Bedrock AgentCore Runtime, version 2 on Arm: 0.1276 dollars per vCPU-hour (a vCPU is a virtual processor)
    and 0.0169 per GB-hour, billed per second. The processor costs nothing while it waits. The model is extra.

The runs are illustrative. The short one takes 36 seconds: 24 of waiting for the model and 12 of running tools, so the
processor is busy for a third of the time. The long one takes eight hours with the same share, on one vCPU and 2 GB.
The 30,000 dollars a month for the people who look after a harness of your own are an assumption.

What to look for: how small the second meter is for the short run, and how far away the crossover lies.
"""
SESSION_HOUR = 0.08                       # Claude Managed Agents, dollars per running session-hour
VCPU_HOUR, GB_HOUR = 0.1276, 0.0169       # AgentCore Runtime, dollars
VCPU, GB, CPU_SHARE = 1, 2, 1 / 3         # illustrative; the processor is busy only while tools run
OWNED_MONTHLY = 30_000                    # an assumption: the people who look after your own harness


def session_metered(seconds):
    return seconds / 3600 * SESSION_HOUR


def resource_metered(seconds, cpu_share=CPU_SHARE):
    hours = seconds / 3600
    return hours * cpu_share * VCPU * VCPU_HOUR + hours * GB * GB_HOUR


def crossover(rented_per_run, own_per_run=0.0):
    """Runs per month at which your own harness and the rented one cost the same."""
    return OWNED_MONTHLY / (rented_per_run - own_per_run)


def main():
    token_bill = 0.3293   # the running example on a rolling breakpoint, from run_meter.py
    for label, seconds in (("36-second run", 36), ("eight-hour run", 8 * 3600)):
        s, r = session_metered(seconds), resource_metered(seconds)
        print(f"{label}: session-metered ${s:.4f}, resource-metered ${r:.4f}", end="")
        print(f" ({s / token_bill:.2%} of the short run's ${token_bill} token bill)" if seconds == 36 else "")
    print(f"eight hours with the CPU busy throughout: ${resource_metered(8 * 3600, cpu_share=1):.2f}")
    quarter = session_metered(15 * 60)
    print(f"a fifteen-minute session: ${quarter:.2f} of runtime; crossover at ${OWNED_MONTHLY:,} a month: "
          f"{crossover(quarter):,.0f} runs a month")
    long_run = session_metered(8 * 3600)
    print(f"for eight-hour sessions at ${long_run:.2f} each the crossover falls to {crossover(long_run):,.0f} "
          f"runs a month")
    assert round(session_metered(36), 4) == 0.0008 and round(quarter, 2) == 0.02
    assert round(crossover(quarter)) == 1_500_000


if __name__ == "__main__":
    main()
