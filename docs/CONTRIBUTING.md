# Contributing

Thanks for wanting to help out Hunterlog. I greatly appreciate any pull requests,
bug reports, and feature requests. 

I try to keep the next development version in a dev branch. Usually with some
sort of version indicator like dev8, dev9, etc. I try to keep direct commits to
main to a minimum but sometimes hotfixes and workflow changes need to be done
immediately.

This means that the latest `dev` may have changes vastly different from `main`.
This will affect my ability to merge in changes against `main` because when I go
to merge into the latest `dev` there are usually conflicts I have to manually resolve.

If you have any questions you can reach me on the Hunterlog [Discord](https://discord.com/invite/DfqMVMuMnG)
or via email which you can get from [qrz](https://qrz.com/db/NU4J).


## Reporting Bugs & Suggesting Features
- Search existing issues before opening a new one.
- Include steps to reproduce, expected behavior, and environment details.
- The more you include the easier it is to figure out the problem.
- General questions can be asked in the Discussion area on github or in the Discord server.
  

## Getting Started with the code
1. Install node.js (v22 perhaps later)
2. Fork the repository on github and clone your fork.
3. Install dependencies using `npm run init`
4. Make changes and run the source with `npm run start`
5. If you want to make an executable run `npm run build`. Then you can use that on your system.


## Submitting Pull Requests

I completely welcome changes but I just wanted to add some guidelines to keep things
easy for myself. The most important is the first one in this list:

- Base your changes off of the highest numbered `dev` branch.
- Keep changes focused and a small as possible (depending on the change, obviously).
- Open a pull request with a clear summary of what changed and why.
- Make sure pull request also points to the proper `dev` branch.