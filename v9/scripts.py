# beats: (text, [clip ids], ui_title or None)
CFB_CLIPS={'till':[13736697,4122971],'counter':[13737109,9046236,13736683],'payroll':[5466777,8479058,6266262],'shop':[5707938,7754395,4081583],'card':[3912850,5240825]}
SOV_CLIPS={'alarm':[7594018,7593912],'routine':[12322593,7171014],'training':[6454274,6455340,6389558,6388406],'desk':[4872863,4928384]}
ADS=[
 dict(job='job-1798467216722',vid='5f5cf3e2',kind='cfb',thumb='(THE LEAK\nHAS A NAME)',beats=[
  ("Your competitor fixed this leak. You haven't. Yet.",'presenter',None),
  ("Busy counter, full till, payroll due, and sales still flat?",'till',None),
  ("Guessing costs more than checking, every single week.",'payroll',None),
  ("The Closed for Business Scorecard checks your register first.",'counter','REGISTER CHECK'),
  ("Then it scores every category, honestly, in plain English.",'shop','SCORE BY CATEGORY'),
  ("And it ranks your fixes in payoff order.",'card','RANKED FIX LIST'),
  ("One clear score. One fix list. One first move today.",'shop','FIRST MOVE: TODAY'),
  ("It's free, and it takes minutes, not another month.",'till',None),
  ("Tap the link. It's free. Fix the biggest leak first.",'presenter',None)]),
 dict(job='job-1798467216722',vid='e5344551',kind='cfb',thumb='(STOP\nGUESSING)',beats=[
  ("POV: the leak finally has a name, and a fix.",'presenter',None),
  ("Customers at the counter. Cards tapping. Till still short.",'card',None),
  ("Payroll lands Friday whether sales showed up or not.",'payroll',None),
  ("The Closed for Business Scorecard finds where money escapes.",'till','CASH LEAK FOUND'),
  ("Register check first. Category scores second. No vague advice.",'counter','REGISTER + SCORES'),
  ("Then a ranked fix list, biggest payoff at the top.",'shop','RANKED FIX LIST'),
  ("You see the score, the leak, and today's first move.",'shop','FIRST MOVE: TODAY'),
  ("Free to run. Minutes to finish. Built for owners.",'counter',None),
  ("Tap the link. It's free. Name your leak today.",'presenter',None)]),
 dict(job='job-1798467216722',vid='33034412',kind='cfb',thumb='(FIX ORDER\nIS EVERYTHING)',beats=[
  ("What changes first? The order you fix things in.",'presenter',None),
  ("Most owners fix the loud problem, not the costly one.",'shop',None),
  ("Meanwhile the till, the counter, and payroll keep leaking.",'till',None),
  ("The Closed for Business Scorecard checks the register first.",'counter','REGISTER CHECK'),
  ("It scores every category so weak spots can't hide.",'payroll','SCORE BY CATEGORY'),
  ("Then it ranks fixes by payoff, not by noise.",'card','RANKED FIX LIST'),
  ("Start at the top. One move today. Then the next.",'shop','FIRST MOVE: TODAY'),
  ("Free, fast, and specific enough to act on immediately.",'till',None),
  ("Tap the link. It's free. Fix in the right order.",'presenter',None)]),
 dict(job='job-1798549369177',vid='f79e2737',kind='sov',thumb='(DRIFT\nENDS HERE)',beats=[
  ("Three warning signs drift is costing you another month.",'presenter',None),
  ("Alarm ignored. Morning wasted. Training skipped again.",'alarm',None),
  ("Another week gone, same habits, same drift, same result.",'routine',None),
  ("The Sovereign System: Daily Routine Map for every day.",'desk','DAILY ROUTINE MAP'),
  ("Morning Checklist to start. Evening Review to close.",'desk','MORNING CHECKLIST'),
  ("Weekly Reset to correct course before drift compounds.",'training','WEEKLY RESET'),
  ("Four deliverables. One system. All for $299 total.",'desk','EVENING REVIEW'),
  ("That's $299 for focus, strength, and days that count.",'training',None),
  ("Tap the link to start. Own tomorrow morning first.",'presenter',None)]),
 dict(job='job-1798549369177',vid='ff1240fe',kind='sov',thumb='(YOUR DAY\nNEEDS A SYSTEM)',beats=[
  ("POV: the drift finally has a name, and a system.",'presenter',None),
  ("Alarm rings. You snooze. The day starts behind.",'alarm',None),
  ("No routine, no training, no review. Just reaction.",'training',None),
  ("The Sovereign System gives every day a written structure.",'desk','DAILY ROUTINE MAP'),
  ("Daily Routine Map. Morning Checklist. Evening Review.",'desk','MORNING CHECKLIST'),
  ("Weekly Reset, so one bad day never becomes a month.",'routine','WEEKLY RESET'),
  ("All four deliverables, one system, for $299 total.",'desk','EVENING REVIEW'),
  ("Focus and strength, built step by step, daily.",'training',None),
  ("Tap the link to start. Run your day on purpose.",'presenter',None)]),
 dict(job='job-1798549369177',vid='69ef1798',kind='sov',thumb='(ORDER YOUR\nDAY FIRST)',beats=[
  ("What changes first? The order your day runs in.",'presenter',None),
  ("Alarm first, then routine, then training, then desk.",'alarm',None),
  ("Skip the order and drift fills every gap.",'routine',None),
  ("The Sovereign System maps that order for you daily.",'desk','DAILY ROUTINE MAP'),
  ("Morning Checklist opens it. Evening Review closes it.",'desk','MORNING CHECKLIST'),
  ("Weekly Reset fixes the weak spot before it spreads.",'training','WEEKLY RESET'),
  ("Four deliverables, one system, one price: $299 total.",'desk','EVENING REVIEW'),
  ("No guessing. No drifting. Just the next right step.",'training',None),
  ("Tap the link to start. Put tomorrow in order tonight.",'presenter',None)]),
]
if __name__=='__main__':
 for a in ADS:
  s=' '.join(b[0] for b in a['beats']); print(a['vid'],len(s.split()),s)
