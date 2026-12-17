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
