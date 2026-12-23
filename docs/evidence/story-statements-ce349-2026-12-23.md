# The 16 new story statements, beside your own words (CE-349)

FROZEN 2026-12-23. For the owner to read before the migration; the words are copied from `docs/stories/`.

Each story will show the statement. Your words are kept in full, unchanged, as a separate record the story links to.

The other 21 stories keep their current title as their statement, so they are not listed.

## US-9: Build the whole framework, dogfood it here, then deploy it across every repo; no server to manage

**New statement**

The end goal is to build the entire system described in FRAMEWORK.md as something the owner can deploy across all their repos. There is one versioned implementation, which starts in this repo and is dogfooded here; how new repos adopt it is figured out after that. It should just be text in a repo that Claude Code manages: a server the owner has to start and manage is an anti-goal, though it can start its own server as a ritual if needed.

**Your words**

> **Owner's words (verbatim)**
>
> > i think a server i have to start and manage is not just a non-goal, its an anti-goal. i would
> > like for it to just be text in a repo that claude code manages - it can start its own server as
> > a ritual if needed
> >
> > one versioned implementation is good, lets start with it in here and dogfood it, then we'll
> > figure out how to adopt it in new repos
> >
> > aside from that the charter seems not incorrect, but is that all we're doing? the end goal is
> > to build the entire system described in framework.md as something i can deploy across all my
> > repos
>
> **Notes**
>
> AGENT: the charter before this answer scoped the work to the record engine (FRAMEWORK §8.0)
> alone. Recorded as DEC-10; the charter was widened to the whole framework and confirmed.

## US-12: Sessions leave an after-action review so the framework can be taken stock of and improved

**New statement**

At some point the owner will need to take stock of how this framework is working out and improve it, so sessions need to note, in a sort of after-action review, what worked well and what could be improved; the owner has not really thought this through. The after-action review and a periodic review are for both the project and this framework, which is itself a project, so it applies to itself. The owner triggers this by hand for now, so it can just be a task, and does not need it built right now.

**Your words**

> The owner, 2026-10-09 (session 2026-10-09d), asking for a few notes to be added:
>
> > at some point we will need to take stock of how this framework is working out and improve it, and this means we need sessions to note in a sort of aar what worked well and what could be improved? i havent really thought through this so just write it down first
>
> This is a first note, not a design. The owner has not thought it through. Intent: sessions leave a short after-action review (what worked well, what could be improved) so the framework can later be taken stock of and improved. Open: where it is stored, its shape, who reads it and when. Not built.
>
> **Amendments**
>
> - **2026-10-15c (claude-code/claude-opus-5-5):** Owner, 2026-10-15c, verbatim: "aar and periodic review - both for the project and for this framework, but this framework is a project so it should apply to itself. currently i trigger this manually so it can just be a task, i don't need it built right now"
>   AGENT: said after a management-theory review of the framework in session 2026-10-15c, which named the missing learning loop (AAR, management review, retrospective) as the framework's main gap; filed as a task.

## US-14: Design for safety and maintainability: adopt the DfS regulation's and BCA's DfM (F.A.M.E.) principles in the framework

**New statement**

The principles of design for safety and design for maintainability seem relevant to the framework, although nothing here is a building. The owner said okay to the agent's proposal: first a hierarchy of controls as a principle and a residual-risk register that travels with the work, then, as a task, a design review with the F.A.M.E. questions when a task above a threshold is promoted to NOW. The principles and the F.A.M.E. acronym are added too, since they might be used at a project's architectural design stage, and if something goes wrong with the process the intent can be re-derived from the principles.

**Your words**

> The owner, 2026-10-10 (session 2026-10-10b), with two attachments: Singapore's Workplace Safety and Health (Design for Safety) Regulations 2015 (S 428/2015, consolidated to 1/6/2024), and an excerpt on BCA's Design for Maintainability with its F.A.M.E. principle and five design considerations.
>
> > i just discovered the idea of design for safety and design for maintainability (from architecture). design for safety is an actual law (WORKPLACE SAFETYAND HEALTH ACT
> > (CHAPTER 354A)
> > WORKPLACE SAFETYAND HEALTH
> > (DESIGN FOR SAFETY) REGULATIONS 2015) that mandates safety procedures and records and handing off records with projects. dfm is a bca thing (https://www1.bca.gov.sg/growth-and-transformation/facilities-management/design-for-maintainability/) that makes things maintainable.
> >
> > we're not building buildings here but the principles seem relevant, how would you adopt them and where would they go?
>
> The agent mapped the regulation onto the framework and proposed: (1) a hierarchy of controls as a principle; (2) a design review when a task is promoted to NOW, carrying the F.A.M.E. questions, above a threshold; (3) a residual-risk register that travels with the work (invariants, carried into deploys); (4) the threshold. It recommended doing 1 and 3 first and 2 as one task, and asked to record this, file the work and draft the principle text.
>
> > Okay. Add the principles too, and the FAME acronym, since we might want to use that during a projects architectural design stage, and if something goes wrong with the process we can re-derive the intent from the principles
>
> The excerpt's text of the F.A.M.E. principle, as attached:
>
> > 1) Forecast maintenance – Designers should understand the impact of their designs and the expected downstream maintenance works, thereby making necessary upstream design provisions.
> > 2) Access for maintenance – Designers should give due considerations for all areas requiring access for inspection and maintenance, thereby making necessary design provisions.
> > 3) Minimise maintenance interventions - Designers should give adequate attention to materials performance and detailing to minimise common and critical defects.
> > 4) Enable simple maintenance – Designers should consciously consider standardisation and prefabricated components to facilitate easy inspection and productive maintenance.

## US-17: The framework runs from files it owns; CLAUDE.md should carry something like a short bootloader pointer, and the framework's own agent roles are defined in it

*Title now:* The framework runs from files it owns; CLAUDE.md carries only a bootloader pointer, and every agent role is defined in the framework

**New statement**

The rule that the top level coordinates belongs in the framework, not in CLAUDE.md, since an adopted framework should not depend on the user making no changes to CLAUDE.md. The owner's thinking, open to better ideas, is that what hooks into CLAUDE.md should be like a short pointer out, like a bootloader, so the framework runs without too much changing in CLAUDE.md. The coordinator agent, and any scout or explorer agents the framework uses, should be defined or listed in the framework, copied in from a global config if that is where they are now, unless only Claude's default or built-in agents are used, in which case this is not needed.

**Your words**

> Owner, 2026-10-13a, on whether the "top level coordinates" rule (DEC-16, FRAMEWORK §6.6) should go into the global ~/.claude/CLAUDE.md so it applies in repos that have not adopted the framework:
>
> "It shouldn't be in Claude md, it should be in the framework, since this framework when adopted shouldn't depend on the user not making changes to Claude md. It does need to hook into Claude md but it should be like a short pointer out like a bootloader, then we can run the framework without too much changing in Claude md? At least that's what I was thinking, any better ideas?
>
> Also the coordinator agent should be defined or included in some list of agents? Iirc we also use scout or explorer agents, those should be somewhere in here, although the agent description might currently be in some global config maybe, but that should be copied into here. Unless we only use Claude default or built in agents in which case nvm"

## US-20: A green gate is enough to ship

*Title now:* A green gate is enough to ship: a framework principle (audio-workspace feedback item 2)

**New statement**

A green gate is enough to ship, as a principle of the framework. Tests are automated and as thorough as possible, so a change nobody tried by hand can go to production when the gate passes.

**Your words**

> But yes item 2 should be a framework principle
>
> (Item 2 of audio-workspace's `docs/context-engine-feedback.md`, which quotes the owner's earlier words there, audio-workspace session 2026-11-06b, D-407:)
>
> > "all tests should be as comprehensive as possible and always automated, so that i can have maximal confidence that any change made blindly, with no human playtest, can be pushed to prod (currently staging but you get the idea) as long as the gate passes"
>
> > "a green gate is enough to ship can be a repo wide rule yes"

## US-21: Closing eagerly fits ephemeral conversations and long-lived sessions fit design; maybe cheap enough sessions end the need for long-lived ones

*Title now:* Close eagerly fits ephemeral conversations, long-lived sessions fit design; or make sessions cheap enough (audio-workspace feedback item 7)

**New statement**

The owner feels that closing eagerly is a better fit for ephemeral conversations, while long-lived sessions are better for design conversations. Maybe, if sessions can be made cheap enough, long-lived sessions will never be needed.

**Your words**

> Item 7 - hmm I feel like close eagerly is a better fit for ephemeral style convos while long lived sessions are better for design conversations, but maybe if we can make sessions cheap enough then we'll never need long lived sessions

## US-23: Measure what the planner's model, the agent split and compaction do to cost and quality

**New statement**

The owner has no numbers on whether the planner makes a difference and with what kind of tasks, though they are pretty sure it does, so maybe a few tokens are spent on running a sonnet planner in parallel and having another agent compare the plans. How to split work between agents (100k tokens times 5, 250k times 2, or 500k with one) is to be worked out with caching and context rot in mind, and auto-compaction, which might save more tokens than dividing the work and might give better results or might forget things, maybe needs an experiment. Mechanical tasks can go to haiku, and the owner asks whether its 30k context can be cut down, or whether one haiku agent can be kept around, compacted and given all the mechanical tasks, although for haiku this is not super important.

**Your words**

> Owner, 2026-11-08 (session 2026-11-07e):
>
> > Maybe we burn a few tokens and run a sonnet planner in parallel and get another agent to compare the plans? Just to see if the planner makes a difference, and if so then with what kind of tasks - I'm pretty sure there's a difference but I don't have numbers or stats
> >
> > Is 100k tokens times 5 agents or 500k tokens with 1 agent better? 250k times 2?I'm not sure how caching works with Claude's api so I'll need you to figure out the optimization, and there's also context rot to be concerned about. I haven't looked into auto compaction though, that might help with tokens more than divide and conquer, and the extra compacted context might produce better results? Or maybe it'll forget or start getting things wrong, not sure how it'll go, maybe it needs an experiment
> >
> > Mechanical tasks to haiku is good but is there a way to cut down the 30k context? Although I guess for haiku it's not super important hmmm, tokens are cheap, but maybe can we keep the haiku agent around, run compact, and get it to do all the mechanical tasks?
>
> Earlier in the same exchange, the owner asked: "How's it going, and how's the opus planner doing relative to sonnet? Or is that not really part of the tasks being run now? If not then nvm, but anything we can do to minimize token cost or improve out ones is welcome. Also what do you think haiku might be good for"

## US-24: Questions carry context and a recommendation; decide what is derivable (with fable's opinion) or cheap to reverse instead of asking

**New statement**

Whenever there are questions, the agent gives context and makes recommendations when it asks, and where possible gets fable's opinion instead of asking the owner, if the question can be decided from first principles from the project goals or the owner's other decisions. If a choice can be reversed without too much cost and does not change the project direction, the agent just goes ahead with something reasonable, even if it or fable is not fully sure. When the owner asks what the open questions are, each comes with context and a recommendation, and with fable's opinion too if there is no clear recommendation.

**Your words**

> Owner, 2026-11-06, said in audio-workspace (its session 2026-11-06d, recorded there as its D-413), verbatim:
>
> "Btw whenever there are questions,  make recommendations and give context when you ask, and where possible get fables opinion instead of asking me, if it can be decided from first principles from the project goals or other decisions I made. Or if it can be reversed without too much cost and doesn't change the project direction then just go ahead with something reasonable even if you or fable aren't fully sure. And note this in the context engine feedback too"
>
> Owner, 2026-11-09, in this repo (session 2026-11-07e's thread), verbatim:
>
> "What are the open qns? Give me context and recommendations for each and get fables opinion too if there's no clear recommendation"
>
> Owner, 2026-11-10, in this repo (session 2026-11-10a), answering ASK-38 (take D-413 into the framework, option A: intake its words here as a story, then file tasks), verbatim:
>
> "Okay to 37d and 38a and adopt 45"

## US-25: Close before push: the session close is pushed with the work, and the CI verdict is owed to the next session

**New statement**

When the owner asks for a push, the session is closed first and the close goes out in that push, so the owner's pushes are mostly complete: someone else pulling does not wonder why a session is still open, and a session on another PC does not assume an agent died and close it a second time, which at least seems possible to the owner. If CI then has an issue, a new session is opened to fix it. The extra check before a push, which re-runs the tests that read the records, is fine as long as it takes zero extra tokens, and ideally the agent should not need to think about it before continuing.

**Your words**

> btw i've noticed that in many repos, i'll say push and it'll happen during a session, but that means the session close is a new commit that's unpushed. maybe we should have a close and push command, or we should say to close before push? then again i suppose the ci watcher should happen during a session? any idea how to resolve this?
>
> AGENT (2026-11-30a) proposed: when a push is asked for, run the clean close first so it is the last commit, its digest saying a CI verdict is owed; then the Linux gate, one push of HEAD with the close in it, and the watcher reporting in chat; the next session's orient lists "CI verdict owed for <sha>" until a session records it. The push itself stays out of the engine; `session close` only records that the close carries a push.
>
> okay with the flow but get fables opinion too. and continue the gate and push
>
> **Amendments**
>
> - **2026-11-30a (claude-code/claude-opus-5-5):** On the readers re-run before a push (an engine-written ledger line making the tests that read records stale, about 2 min):
>
>   actually as long as it takes zero extra tokens running the extra check is fine, but ideally the agent shouldn't need to think about it before continuing to do stuff
>
> - **2026-12-05a (claude-code/claude-opus-5-5):** Hmm I thought we were going to eagerly close and if ci has an issue we open a new session to fix it? I would rather have my pushes mostly complete since someone else pulling will other wonder why a task session is still open
>
> - **2026-12-08a (claude-code/claude-opus-5-5):** On why the close is pushed eagerly (session 2026-12-08a, answering fable's open call on letting a release close ride the next push):
>
>   okay so the reason for eagerly pushing the record is that a session on another pc may reasonably assume that an agent died and try to abort or close the session, which then introduces a duplicate close. at least this seems possible to me since the next push may not be for days if i swap to another pc

## US-26: BDD / Gherkin as a core part of the context engine

**New statement**

The owner is considering making BDD and Gherkin a core part of the context engine, and wants it thought through first, with fable's opinion.

**Your words**

> oh also, i'm tempted to make bdd / gherkin a core part of this context engine, help me file a task to think about it and get fable's opinion on it too

## US-29: A gate longer than an agent can wait still runs to completion, in every repo with a gate

**New statement**

A gate that takes longer than an agent can wait still runs to the end, in every repo with a gate. There is one obvious, reusable way to run it. What a session needs is in the plugin, with scripts as a backup when the plugin is missing and a simple by-hand procedure when no code can run.

**Your words**

> For the list in 50 and 51 let's accept it as is
>
> For 52 let's have a count and flag anything significant in the convo
>
> Gate cut short is probably an issue we need to solve as many repos have a gate
>
> Let's go with built for 48, since it is more correct, I'll leave the details to you or fable
>
> **Amendments**
>
> - **2026-12-06c (claude-code/claude-opus-5-5):** Anything we need for sessions should be in the plugin, with scripts to run as backups if the plugin isn't installed, and a simplified by hand procedure if theres no code interpreter, isn't this already the case?
>
>   But I guess this was this repos run gate, I would have expected there already to be one obvious correct way to run it that is reusable, is that not the case?
>
>   Hmm okay and let's work on 279, add that to whatever ultracode is doing now

## US-30: The board has a bug label

*Title now:* A bug label on the board (audio-workspace feedback 18, owner 2026-12-11)

**New statement**

A task on the board can be marked as a bug.

**Your words**

> Put into the context engine feedback that we probably need a bug label

## US-31: Lint catches a run-together or unresolved id in written records earlier

*Title now:* Lint catches a run-together or unresolved id in written records earlier (zanzibar feedback 2026-12-07, owner)

**New statement**

Lint should be used to catch a run-together or unresolved id in a written record earlier in the future. The case is put into the context engine feedback too, with the cited example.

**Your words**

> we should use lint to catch that earlier in the future
>
> put this into the context engine feedback too with the cited example
>
> **Amendments**
>
> - **2026-12-11b (claude-code/opus-5.5):** Btw how can this be avoided next time? Is it a context engine thing? Should it be put into feedback

## US-32: Tests on docs probably should not cover the engine's record commits; how to deconflict engine records and Lean should be figured out

*Title now:* Checks over docs do not cover the engine's record commits; deconflict engine records and a repo's own gate (zanzibar feedback 2026-12-07 and 2026-12-11, owner)

**New statement**

If a record commit breaks a repo's Lean check, and updating Lean needs a record, the two may never reconcile. Tests on docs probably should not cover the engine's record commits, since otherwise that breaks the sequencing. How to deconflict engine records and Lean should be figured out, and this goes into the context engine feedback with this specific case as a study.

**Your words**

> Hold on so of the record commit breaks lean but I need to update lean in a record isn't that something that will never reconcile
>
> Also record in context engine feedback that tests on docs probably shouldn't cover the record commits otherwise that breaks the sequencing, and include this specific case as a study
>
> And we should figure out how to deconflict engine records and lean, and also add this to the engine feedback if it's not in there

## US-33: The 2-hour limit on a background command is added to the context engine feedback

*Title now:* The kit says the harness stops a background command after 2 hours (intervals feedback 2026-12-07, owner)

**New statement**

The harness stops a background command after 2 hours, and that time limit is added to the context engine feedback.

**Your words**

> Also add this time limit to the context engine feedback

## US-36: manual-mode is split so a subagent reads only the fraction it needs

**New statement**

Manual mode is broken up so that a coordinator tells subagents to do things and a subagent needs only a fraction of it, and so a lot less context. Some possible splits are compared by total token cost, and the owner wants the cheapest, counting the rest of the overhead (Claude Code itself, the remote control feature, memory files, CLAUDE.md), which is expected to shift the sweet spot, and cache hits and timeouts; a subagent probably should read the shared part as well as its own. If the maths does not work out, it can be found by experiment, for example by starting a subagent without the plugin in a CLI and checking its context size.

**Your words**

> Actually yes make this a task, let's break up manual mode so a coordinator tells subagents to do stuff and a subagent only needs a fraction of it, so each needs a lot less context. Can you come up with some possible splits then do some math to figure it the total token cost for each option and minimize cost
>
> **Amendments**
>
> - **2026-12-13a (claude-code/opus-5.5):** No wait you need to include the rest of the overhead, Claude code itself has a bunch of stuff, and the remote control feature also adds stuff, there are memory files, claude.md, etc that add overhead and that are expected to shift the sweet spot. And I'm guessing that for the subagent to have enough context about what it's doing, it probably should read the shared part as well as its own? 
>
>   After adding up the stuff for manual mode plus all the overhead and then accounting for cache hits and timeout, we want the cheapest option. If mathndoesnt work out we can experiment and you can start a subagent without the plugin in a cli and check it's context size or something
