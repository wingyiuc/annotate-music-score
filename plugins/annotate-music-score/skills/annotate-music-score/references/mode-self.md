# Self → part

The player tells you what to mark ("breath after the first note of 34", "circle every pp in the
slow movement", "write 'in 1' at the Presto", "mark all the key changes"). There's no outside source;
the player's words are the source.

1. Prepare the part and map the bars as usual (SKILL.md steps 1–2). Only map the movements the
   player is asking about if the part is long, but map each of those completely.
2. For each request, crop the bars (`crop_bars.py`) and write marks with `why` = the player's
   words. For "every …" requests, fan out one agent per movement to find all instances in the
   crops (e.g. every printed `pp`), and list each one as its own mark.
3. Render, then run **lens 1** (bar by bar) and the judge before showing the player. Lenses 2–3
   apply only if the player's requests mention the whole piece or other players.
4. Hand over the PDF and the review app. Later requests go into the same `marks.json`, so one
   part collects all of the player's marks over time. Pick an ink (`pencil` suits personal marks)
   and keep it.
