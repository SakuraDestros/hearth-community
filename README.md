# Hearth Community

A Windows chat client for people who run language models locally. Start as a guest, create a companion profile or branch a conversation from selected exchanges. Review what goes into the next request before you send it.

[Setup and backup guide](README.txt) ? [Conversation branching](branching.py) ? [Context budgeting](turn_budget.py) ? [Version history](HISTORY.md)

## Try it without a model

1. Choose **Code ? Download ZIP**, extract the repository to a writable folder and install Windows Python 3.11 or 3.12 with Tk.
2. Run `CHECK_PACKAGE.cmd` to verify the original package files. Then open `TRY_PRACTICE.cmd`.
3. Choose **Settings ? Connect** and check for the practice banner. Send two fictional messages and compare the responses. Practice uses a scripted server.
4. Choose **Quit Hearth** when finished. For a real session start your local model server separately and open `RUN_HEARTH.cmd`.

## Development status

Version 0.4 is a source preview. All 45 Python tests passed in a Windows development environment. Clean installation qualification is pending. Run `RUN_TESTS.cmd` to check your setup.

Keep conversation files and exports private. Back up your library before changing versions. No model weights are included.

[Android preview](https://github.com/SakuraDestros/hearthnano-community) ? [Local model evaluation with Clover](https://github.com/SakuraDestros/clover-lab)


[Apache 2.0](LICENSE) ? [Attribution](NOTICE) ? [Usage notes](DISCLAIMER.md)
