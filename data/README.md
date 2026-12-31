# Bundled data

`community_model.json` and `hardware.json` are derived from
[OpenML dataset 42737](https://www.openml.org/d/42737), uploaded by Sven Peeters and declared
CC BY on OpenML. Please cite Peeters, Melnikov and Hüllermeier, *Performance Prediction for
Hardware-Software Configurations: A Case Study for Video Games*, IDA 2021.

The dataset combines pages collected in June 2020 from userbenchmark.com, fpsbenchmark.com and
techpowerup.com. RigScope does not redistribute the rows. It ships fitted parameters and factory
specifications.

## What was excluded

- All 24,624 rows labelled `fpsbenchmark`. Every one of their 24 games has the same medium to max
  ratio (mean 1.322, standard deviation 0.116). Real games do not behave that way, so these rows
  are calculator output rather than measurements.
- Player reports of 0 FPS or above 500 FPS.

## What remains

Player-reported average FPS in bins of 10. Values cluster on round numbers, so many were read off
or typed in rather than captured by a tool. RAM, drivers and patches were not recorded. The
hardware ends in mid-2020 and the model covers 16 games at 720p, 1080p and 1440p.

## Rebuild

    uv run --with numpy tools/train_model.py path/to/dataset.arff

The script checks the dataset's SHA-256, writes both files and prints the validation results.
