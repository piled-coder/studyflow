# Contributing

Thanks for helping improve StudyFlow!

## Development
1. Fork and clone the repository.
2. Use Python 3.10 or newer.
3. Run the app with `python -m studyflow`.
4. Run tests with `python -m unittest discover -s tests -v`.

StudyFlow intentionally uses Python's standard library to keep setup simple and local/offline use reliable.

## Guidelines
- Keep the app local-first. Do not add telemetry or transmit student data without clear, explicit opt-in.
- Prefer small, focused changes.
- Validate user input in the data layer, not only in the interface.
- Add or update tests for fixes and new features.
- Keep the interface usable on mobile and desktop.
- Explain any new dependency and why it is needed.

## Issues and pull requests
Include steps to reproduce bugs, expected behaviour and actual behaviour. For feature proposals, describe the student problem the change solves.
