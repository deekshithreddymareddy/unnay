# Contributing

Thank you for helping. Small changes are the easiest to check.

1. For anything bigger than a small fix, open an issue first and describe what you want to
   change.
2. Make a branch, change the code and add a test.
3. Run the tests: `python -m pytest`. All of them have to pass.
4. Open a pull request. Say in plain words what changes for a visitor.

## Rules for the code

- Simple Python: plain `if` and `else`, clear names, one step per line. Every function has a
  short docstring that says what goes in and what comes out.
- No new packages without a good reason, and no JavaScript libraries.
- Pages have to work without JavaScript, with a keyboard and on a phone that is 360 pixels
  wide.

## Rules for the astrology

- Every rule needs its source: book, chapter and verse. If there is none, the text has to call
  it a modern method.
- Add the rule to [RULES.md](RULES.md), write a test with fixed values, and compare it with
  PyJHora if PyJHora has it.
- Positions are always calculated. A language model never calculates anything.

## What we do not accept

- Predictions about death, illness or accidents, fear, or promises
- Gemstones, paid pujas or anything else to buy, and fasting. Simple free remedies have their own
  chapter (`vama/remedies.py`), each with its source
- Invented reviews, customer numbers, countdowns or other pressure
- **Real birth details of any person**, also in tests, pictures and issues. Use made-up people.

## Licence

Your contribution is published under the AGPL, version 3 or later, like the rest of the
project.
