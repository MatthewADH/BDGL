# Experiment: Unicode Braille Passthrough

## Objective

Determine whether screen reader translation tables
preserve Unicode braille dot patterns.

## Results

Unicode braille passthrough was successful in Notepad using
both NVDA and JAWS with the following translation tables:

- UEB Grade 1
- UEB Grade 2
- Computer braille

The Unicode braille characters were displayed as their
corresponding dot patterns without unwanted translation.

## Conclusion

Unicode braille is a viable encoding for graphical output
through existing screen reader text rendering mechanisms.
No custom translation table or translation table switching
was required in the tested configurations.

## Dynamic Rendering

Tested programmatic updates to a wxPython TextCtrl
containing Unicode braille characters.

### Results

- SetValue alone does not trigger a braille refresh.
- ChangeValue alone does not trigger a braille refresh.
- Repeatedly setting the same insertion point does not
  reliably trigger a braille refresh.
- Alternating between two insertion point positions
  reliably triggers braille updates.
- Programmatic caret movement does not trigger speech.

Successful results were observed with both NVDA and JAWS.

### Conclusion

Dynamic graphical braille output is feasible using
standard accessible Windows text controls without
requiring a dedicated screen reader bridge.

Further testing is required to determine achievable
refresh rates, full display utilization, focus behavior,
and cursor routing compatibility.

## Braille Context Presentation

NVDA initially prepended the edit field indicator (edt)
to the graphical content.

Changing the Focus Context Presentation setting to
"Only when scrolling back" successfully removed the
indicator from the beginning of the braille presentation.

This allows graphical content to begin at the first
braille cell without modifying the application control
or requiring an NVDA add-on.

### Rendering Performance

Hardware: Refreshabraille 18, third generation.

| Screen Reader | Minimum Frame Interval | Refresh Rate |
|---|---:|---:|
| NVDA 2021 | 50 ms | 20 FPS |
| JAWS 2020 | 100 ms | 10 FPS |

Dynamic rendering was achieved using a wxPython TextCtrl
with Unicode braille content and alternating caret positions.

The results demonstrate the feasibility of real-time
graphical braille output without a dedicated screen reader
bridge.

Rendering performance varies between screen readers.
Further testing is needed to determine the effects of
screen reader version, display model, connection method,
and frame complexity.

### Frame Complexity

Rendering performance was compared between frames
with a small number of changing braille cells and
frames in which every cell changed.

No noticeable difference in achievable refresh rate
was observed.

This suggests that the number of changing cells is
not a significant rendering bottleneck under the
tested conditions.

Full-frame rendering will therefore be preferred for
the initial implementation.

