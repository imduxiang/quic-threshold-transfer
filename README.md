# QUIC alarm-threshold transfer — numerical reproduction

This package supports offline verification of the fresh 1,000-group evaluation. It includes stored probabilities, paired contrasts, the eight original Holm tests, and all chronological-block sensitivity results. Run `python -B verify.py` in an environment with NumPy and Python 3.12. The example is a controlled loopback evaluation with supplied three-connection groups.

The numerical verifier works from saved scores. Model artifacts and raw capture examples are separately governed by their release rights.

## Frozen inference and capture sample

Install the packages in requirements-technical.txt in a separate environment.
Run python -B technical/verify_technical.py. Use only the supplied serialized models after validating the release hashes.
The sample is the first complete fresh test group, with five clients and two conditions.
It contains original capture bytes, including capture timestamps and loopback endpoints.
Only capture files and their minimal port and feature references are included.
The test and calibration score arrays are shared by both verification commands.
