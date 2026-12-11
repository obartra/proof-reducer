# PR E work log

2026-12-03 22:05:44 CET: New eight-hour block. Stack on open PR 9/ac9e202. Internal free 38.77 GB; no Stage 1 compiler running. Existing current results, baseline/cone only. $0/no merges. Hard 15 GB floor, 11 GB shutdown reserve, 27 GB outer stop, 36 GiB RSS. Baselines/caches/receipts/logs/evidence/setup state protected.

22:12 CET: Pure tests 81 pass; Lean 4.34.1 integration passes. Provisional new A: Nonvanishing 3226 (3124oldC+102oldB), GRH 177. Old retainedA 87 separate. Measured initial 1800-module batch 907 commands, 9,898,669,697prospective write bytes. Full 3226 cannot fit current conservative per-build allowance; disk-sized prefix first. No declarations removed yet.

PR E 2026-12-03 22:13:59 CET: nonvanishing-classify reference prune active; free 38777049088 B, peak owned RSS 19775488 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR E 2026-12-03 22:15:24 CET: nonvanishing-new-a reference prune active; free 38603915264 B, peak owned RSS 19300352 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-03 22:48 CET: Os will recover roughly 8 GB. Current run continues with original 10 GB write/1800affected-module bounds. No new erase approval. Fullnew 3226cohort forecast 15,958,209,608 B;old 87forecast15,491,572,605 B. Fullcohort admission needs about 42.5 GB includingfloor/shutdown/finalization; larger future batches require an actual newfree-space check.

2026-12-03 22:06:34 UTC: hour 1. {"at":"2026-12-03 22:06:34 UTC","phase":"Nonvanishing new-A first batch compiling","selected_commands":907,"affected_modules_upper_bound":1800,"free_bytes":45346111488,"minimum_free_bytes":34499166208,"peak_owned_rss_bytes":16125034496,"baseline_builds":0,"accepted_removals":0,"source_commit":"6c5fe42a15071df003888435c9c301b6aff7ce45","next":"Complete build and exact inventory; bisect only failure. Later GRH, retained 87 retry, optional 211lexical, CI/report. Os recovering 8 GB; no additional erase approval."}

PR E 2026-12-03 23:15:25 CET: nonvanishing-new-a reference prune active; free 45320581120 B, peak owned RSS 16125034496 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-03 23:44 CET: Firstnew-A907command candidate compiledall 1800affectedmodules in 3267.664 s; inventory rejected 193 modules/219missing+129extra records.43missing+30extra occurrences usefrozen-cone keys, not 73distinctabsentconstants. No kernelreplay/newcuts. Firstfailed-artifactcleanup10746files, observed 44389236736→45340733440B (+951496704B); no setup/cache/log/receipt/provenance/evidence erased. Module-halving420command control active; ifsecondinventoryfails, knownwatcher will stopowncontroller atcheckpoint for existinghashedgrouprecovery. Repeatedbisection otherwiseinvalidates/rebuilds 1800 modules. A read-only tested 907scope+firstdiff preview retains 522direct+95sourcedeps, leaving 290 retry; second diagnostics may change this. RuntimePython/Lean source stays at 6c5fe42; proposal-filter/cache/unit/nativefixture drafts keptoutsideworktree untilterminal.

PR E 2026-12-04 00:20:31 CET: nonvanishing-tested-recovery reference prune active; free 40794181632 B, peak owned RSS 19087360 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-04 00:23 CET: Two diagnostic builds completed (907 and 420 commands); both compiled and failed exact inventory, with zero accepted cuts. Known owned checkpoint stop recorded; independent fallback reconstruction passed. 290 commands remain after holding 617 inventory/source-dependency group commands. Recovery started from unchanged PRD result, forecast 9,686,889,130 B. New source b8efcb9 passed 84 pure tests and Lean 4.34.1 kernel native fixture (77.823 s). User approved exact 1800 setup list 52e3def3b60e489b9689a8582e6b9784e82f59c6c8efa5a5e88c1c2061a7ed69; hash recheck and erase pending completion. No baseline/cone rebuild or other erase.

2026-12-04 00:24 CET: Exact 1800 setup exception completed after hash/inode/mtime/input rechecks. Host free 40,626,585,600→47,191,715,840 B (observed+6,565,130,240 B). Manifest 52e3def3b60e489b9689a8582e6b9784e82f59c6c8efa5a5e88c1c2061a7ed69,1800 files/6,560,891,532logicalbytes. Unlisted setups/caches/logs/receipts/provenance/evidence retained. Concurrent activity/APFS prevent exclusive physical attribution. Recovery build active.

2026-12-04 00:31 CET: Current 290-command recovery stays at 4 threads. Future jobs may use 6 threads: measured 4threadpeak16.64 GB, linearprojection 24.96GBbelow36 GiB; host 48GiBphysical/free 42% atcheck. All admission/RSS/floor guards unchanged; no live-job or unrelated-job modification. FullGRH 177 forecast 89edited/707affected, 9,950,445,681writebytes +6.3GBgate margin, requiring 42.25GBfree with 26GBfloor/reserve. Futurebatch selection uses actualfree, not this snapshot.

PR E 2026-12-04 01:20:31 CET: nonvanishing-tested-recovery reference prune active; free 34845003776 B, peak owned RSS 16122413056 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-04 01:29 CET: Recovery 290 compiled 1759 modules, then exactinventory foundtwooccurrencesofonehelper: ProbePhysical.lowCanonicalPrimeFamily.congr_simp canonicalowner moves LowPrimeFamily→LowInverseEnergy. Knownwatcher 79790 stoppedowncontroller 30887/child 30901 atfailedcheckpoint; terminal 4080.701 s/zeroaccepted. Five editedcommandsinLowPrimeFamilyheldasgroup; refinedsourceclosedforecastpending. Failed ordinaryartifactcleanup retainsallsetups; newexactsetupmanifestbeingprepared, noerasewithoutseparateapproval.

PR E 2026-12-04 01:30:51 CET: grh-classify reference prune active; free 35447197696 B, peak owned RSS 19775488 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR E 2026-12-04 01:33:36 CET: nonvanishing-refined-recovery reference prune active; free 35351556096 B, peak owned RSS 22757376 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-04 01:35 CET: GRH retained-input classification completed 28.935 s, kernelbaseline/cone reused, classes 177A/37 B/65C independently reproduced. RefinedNN 285trialstartedwith6 threads; actualspacebudget mayselectsubset. Exact 1759newsetupmanifest05fbf1ebccd8d28ec59712866d1b950d74cd069ff33cbc39d9b8c8d137790485 (6,788,457,516logicalB) awaitingexplicitapproval; nothingfromthatlist erased. Hostfree~35 GB. FullGRH 177requires42.25GBincluding9.95GBwrites+6.3GBgate+26GBfloor/reserve; futurestepsuseactualfree.

2026-12-04 02:33 CET: RefinedNN buildonlycheckpoints 258then267commandsbothpassedexactinventory. No resultpromoteduntilfullkernelgate. First 1580modulesandsecond823modulescompiledwith6 threads; peakownedRSS 23.04 GB, sampledhostlow 30.01 GB. New 285cohortdynamicdiskbatchingcontinues. Pendingexact 1759setupsstillnoterased; noadditionalapprovalassumed. GRH/old 87/optionallexicalnextsubjectactualspace.

PR E 2026-12-04 02:33:36 CET: nonvanishing-refined-recovery reference prune active; free 30490173440 B, peak owned RSS 23044227072 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR E 2026-12-04 02:52:15 CET: grh-new-a reference prune active; free 30679420928 B, peak owned RSS 19087360 B. Internal admission checks and shutdown reserve enabled. No baseline build.

PR E 2026-12-04 02:56:03 CET: nonvanishing-retained-a reference prune active; free 30515666944 B, peak owned RSS 19611648 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-04 02:56 CET: NN 268 sourcecommands removed after 4rebuildslots (threeeditedbatches andwarmgate). Independent source/inventory/replayreceiptvalidationpassed; currentaliaspromoted, oldresultkept. Closure 2924 files/399029 lines/5187470 tokens/49092 records; delta 3835 lines/61248 tokens/320 records. GRHattempt admissionrefusedbeforeeditedbuild at 30.559GBfree<32.3GBfloor+shutdown+exportmargin. ZeroGRHrebuilds, retainedkernelresultindependentlyvalidated. Old 87NNretry startedfromnew 268 result, singleeditedcandidate+warmgate(max 2slots), dynamicdiskselection. Pending 1759setupsnoterased; no additionalapproval.

2026-12-04 03:30 CET: Reports updated with acceptedNN 268/3835 lines/61248 tokens/320 records and canonicalremaining 3089A/71 B/853C. Old 87selected22/615affected, guardstoppedat 26,996,674,560freeB after 539built; zeroadditionalcuts, independentfallbackvalidated. No ownedcompilerleft. Optionallexical 211→208A/3C;11 command/120 module/879,669,679Bprefixforecast, butstartuprefusedbeforecopyat 27,957,239,808 B<28 GB. Native435fixturealsoadmission-refusedbeforebuildat27,929,509,888 B; native 43477.823spass, 84purepass. Actionsworkflowactive(API 200),CIpendingonepush. Pending 1759setupsstillnotapproved/noterased. PinnedLeancompilerprimarysourcesmatchedinstalledhashes. Awakeguardfiniteuntilblockdeadline. ResourceavailabilitywillbereevaluatedbeforeCI/final.

PR E 2026-12-04 03:52:09 CET: nonvanishing-lexical-small reference prune active; free 28322131968 B, peak owned RSS 18874368 B. Internal admission checks and shutdown reserve enabled. No baseline build.

2026-12-04 03:20:26 UTC: No ownedcompileractive. Latestlexicalretry passedstartupbutcopyadmissionrefused 28,287,737,856freeB<29,560,505,344required (3,560,505,344Bmetadataforecast). No copy/build; independentfallbackvalidated. Local 435 retry reachedexportadmissionthenrefused 28,274,397,184 B<31,500,000,000required;logskept. Initialproposalpolicy audits 3226NN/177GRHhavezero source/cone-owner violations;accepted 268 independentlyhavezero nonexemptsurvivingrefs and 277ignoredpotential-realizationedges (192theorems/65lemmas/11defs, 122 modules). Sourceunchangedb8efcb9. Evidence locallycommittedbc 7844f; no push/CIyet. Free 28275417088 B. Manualearlierminute-labels are summaries; JSONreceipt epochs are authoritative.

2026-12-04 03:38:52 UTC: CIwindow. No ownedcompileractive; free 28274135040 B belowGRHsmalltrialheadroom. Reports/evidence/relative-links/sourcepolicyauditscomplete. Preparingonepush anddraftPRstack 9,thenoneconfigured22runner-minworkflowwithblockcap30. Source remainsb8efcb9;no baseline/conebuilds. Pending 1759setupsunapproved/unerased. Existingquota/$0limitconfirmationreused, no repeatpermissionask.
