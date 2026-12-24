"""Three small sums for sections 8 and 10 of post 17: how many agents a merge gate can feed, how fast a gate
must be, and how often something fails.

  throughput   N agents each finish a checked branch every T minutes. One merge gate takes G minutes for each
               branch, one at a time. Landings per hour = min(60 N / T, 60 / G). The gate is full at N* = T / G.
  Stripe       Over 1,300 merged pull requests a week are written by agents (Stripe's own report, 19 February
               2026). We ask how many minutes each would have if they were spread evenly over the 168 hours of a
               week and all went through one gate. Stripe does not say that they do.
  failures     Each agent fails at a task with probability p, independently of the others. In a round of N tasks,
               at least one fails with probability 1 - (1 - p)^N.

What to look for: the column "gain", which falls to zero. T, G and p are invented.
"""
T, G = 30, 8                       # invented: a 30-minute task, an 8-minute gate
AGENTS = (1, 2, 3, 4, 8, 16)


def landings_per_hour(n, t=T, g=G):
    return min(60 * n / t, 60 / g)


def main():
    print(f"task T = {T} min, gate G = {G} min, so N* = T / G = {T / G:.2f} agents")
    print("agents  produced/h  ceiling/h  landed/h  gain")
    previous = 0.0
    for n in AGENTS:
        landed = landings_per_hour(n)
        print(f"{n:>6}  {60 * n / T:>10.1f}  {60 / G:>9.1f}  {landed:>8.1f}  {landed - previous:+.1f}")
        previous = landed
    print(f"gate halved to {G // 2} min: ceiling {60 / (G // 2):.1f}/h, N* = {T / (G // 2):.1f}")
    per_hour = 1300 / (7 * 24)
    print(f"Stripe: 1300 / 168 h = {per_hour:.2f} landings/h, so one gate has {60 / per_hour:.2f} min each")
    p = 0.05
    for n in (1, 16):
        print(f"p = {p}: N = {n:>2} parallel tasks, P(at least one failure) = {1 - (1 - p) ** n:.1%}")


if __name__ == "__main__":
    main()
