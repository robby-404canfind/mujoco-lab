from rule import count_hold, ready

count = 0
for _ in range(39):
    count = count_hold(count, 1.2, 1.4)
assert count == 39 and not ready(count)
print("39 samples     WAIT")
assert ready(count_hold(count, 1.2, 1.4))
print("40 samples     LIFT")
for a, b in [(1, 2), (2, 1), (0, 1.2), (1.6, 0)]:
    assert count_hold(count, a, b) == 0
print("At 1 N         RESET")
count = count_hold(count, 1.5, 0.2)
count = count_hold(count, 1.3, 1.7)
assert count == 1 and not ready(count)
print("39 + gap + 1   WAIT  (1)")
