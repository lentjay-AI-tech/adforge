# v16 cure 1 (69ef1798 only; PASS e5344551,5f5cf3e2,f79e2737,33034412,ff1240fe untouched, excluded).
# Single full-frame clip per beat (99000040x in build_v16.py), no stacked duplicates.
# Script/voice unchanged from v15.
# Beats: (text, literal_visual_noun, clip, ui)
ADS=[
 dict(job='job-1798467216722',vid='5f5cf3e2',kind='cfb',thumb='(THE LEAK\nHAS A NAME)',base='bases/cfb-5f5cf3e2-v12.jpg',beats=[
  ("The leak has a name, and your competitor already fixed it.",'counter leak',13737109,None),
  ("Cards tap at the counter, but the till stays short.",'cards counter till drawer cash',990000101,None),
  ("Payroll is due Friday, so count the cash honestly.",'cash calculator',5466777,None),
  ("The Closed for Business Scorecard checks your register first.",'register',13736683,'REGISTER CHECK'),
  ("Then it scores every category in your shop, plainly.",'shop shelves',5707938,'SCORE BY CATEGORY'),
  ("It ranks your fixes in a notebook payoff list.",'notebook calculator',5466767,'RANKED FIX LIST'),
  ("At the counter, serve the first fix today.",'counter customer',9046238,'FIRST MOVE: TODAY'),
  ("Tap a card, run it free, in minutes not months.",'card terminal',990015914,None),
  ("Tap the link below for the free Closed for Business Scorecard.",'owner','owner',None)]),
 dict(job='job-1798467216722',vid='e5344551',kind='cfb',thumb='(STOP\nGUESSING)',base='bases/cfb-e5344551.jpg',beats=[
  ("Stop guessing at the counter why sales stay flat.",'counter',9046236,None),
  ("Customers check out, the till rings, profit still hides.",'till register cafe',9046234,None),
  ("Payroll lands Friday whether the calculator likes it or not.",'calculator cash',6266262,None),
  ("The Closed for Business Scorecard checks the register first.",'register tablet',9046227,'REGISTER CHECK'),
  ("It scores every shop category so weak spots show.",'shop shelves',5707916,'SCORE BY CATEGORY'),
  ("Then it writes your ranked fix list, payoff first.",'ranked fix list notebook',4928387,'RANKED FIX LIST'),
  ("Pick today's first move with your staff, then act.",'shop staff',5707917,'FIRST MOVE: TODAY'),
  ("Free to run. Count the cash in minutes, not months.",'cash notebook',5466765,None),
  ("Tap the link below for the free Closed for Business Scorecard.",'owner','owner',None)]),
 dict(job='job-1798467216722',vid='33034412',kind='cfb',thumb='(FIX ORDER\nIS EVERYTHING)',base='bases/cfb-33034412-v12.jpg',beats=[
  ("Fix order is everything at this counter, starting now.",'counter staff register',9046254,None),
  ("Most owners rearrange the shop, not the costly leak.",'clothing shop',5707918,None),
  ("Meanwhile payroll cash keeps leaving, week after week.",'payroll cash calculator',990000201,None),
  ("The Closed for Business Scorecard checks the register first.",'register POS counter',9046233,'REGISTER CHECK'),
  ("It scores every category, from shelves to clothing racks.",'shelves clothing racks',990000102,'SCORE BY CATEGORY'),
  ("Then it ranks fixes by payoff on the calculator.",'calculator notebook',5466766,'RANKED FIX LIST'),
  ("Start at the counter today. One move, then next.",'shop counter staff',9046255,'FIRST MOVE: TODAY'),
  ("Free, fast, and specific. Count the cash yourself.",'cash fan',5466773,None),
  ("Tap the link below for the free Closed for Business Scorecard.",'owner','owner',None)]),
 dict(job='job-1798549369177',vid='f79e2737',kind='sov',thumb='(DRIFT\nENDS HERE)',base='bases/sov-f79e2737.jpg',beats=[
  ("Drift ends here, starting when that alarm clock rings.",'alarm clock',7594018,None),
  ("Morning coffee first, then a plan, not a scroll.",'morning coffee',7594017,None),
  ("Training skipped again is drift you can measure.",'dumbbell training',6455340,None),
  ("The Sovereign System: a Daily Routine Map for every day.",'daily routine map notebook',4872863,'DAILY ROUTINE MAP'),
  ("A Morning Checklist you write before the day starts.",'morning checklist writing pen notebook',4928379,'MORNING CHECKLIST'),
  ("An Evening Review, written at the desk, closes it.",'desk writing review',4928384,'EVENING REVIEW'),
  ("A Weekly Reset, like training, corrects course early.",'battle ropes training',6455342,'WEEKLY RESET'),
  ("All four deliverables, one planner system, $299 total.",'planner cash dollars',990000104,'$299 TOTAL'),
  ("Tap the link below to get The Sovereign System for $299.",'owner','owner',None)]),
 dict(job='job-1798549369177',vid='ff1240fe',kind='sov',thumb='(YOUR DAY\nNEEDS A SYSTEM)',base='bases/sov-ff1240fe-v12.jpg',beats=[
  ("Your day needs a system, written in this notebook.",'notebook writing',4872859,None),
  ("Morning coffee poured, alarm answered, day starts ahead.",'alarm clock coffee','plate:alarm-coffee',None),
  ("No routine, no training, no review. Just reaction.",'dumbbell training',6455343,None),
  ("The Sovereign System maps your desk day, hour by hour.",'desk laptop notebook',4872866,'DAILY ROUTINE MAP'),
  ("Morning Checklist in the notebook, before anything else.",'notebook checklist writing pen',4872872,'MORNING CHECKLIST'),
  ("Evening Review at the desk, honest and written.",'desk evening review planner pen',990000202,'EVENING REVIEW'),
  ("Weekly Reset, hard as training, before drift compounds.",'pull-up training',6388430,'WEEKLY RESET'),
  ("All four deliverables at your desk, $299 total.",'desk price total',5466772,'$299 TOTAL'),
  ("Tap the link below to get The Sovereign System for $299.",'owner','owner',None)]),
 dict(job='job-1798549369177',vid='69ef1798',kind='sov',thumb='(ORDER YOUR\nDAY FIRST)',base='bases/sov-69ef1798-v12.jpg',beats=[
  ("Order your day first, at the laptop, before reaction.",'laptop desk',4928380,None),
  ("Morning coffee, then routine, then training, then desk.",'coffee routine training desk',990000401,None),
  ("No order, no gym, and the day drifts.",'day drifts idle desk',990000402,None),
  ("The Sovereign System maps that order at your desk daily.",'desk planner notebook',990000403,'DAILY ROUTINE MAP'),
  ("Morning Checklist opens the notebook. Every single day.",'morning checklist notebook writing pen',990000404,'MORNING CHECKLIST'),
  ("Evening Review ends the day in writing, every night.",'evening review pen notebook desk',990000405,'EVENING REVIEW'),
  ("Weekly Reset fixes the weak spot, like battle ropes.",'battle ropes training',990000406,'WEEKLY RESET'),
  ("Four deliverables, one desk system, one price: $299.",'desk planner cash dollars',990000407,'$299 TOTAL'),
  ("Tap the link below to get The Sovereign System for $299.",'owner','owner',None)]),
]
ACTIONS={
 '5f5cf3e2':['counter-serve','till-drawer','cash-count','register-check','shelves-browse','writing-list','counter-serve','card-tap','owner-cta'],
 'e5344551':['counter-serve','till-open','calculator-keys','register-check','shelves-browse','writing-list','staff-shelves','cash-count','owner-cta'],
 '33034412':['counter-staff','clothing-browse','cash-calculator','register-check','shelves-clothing','writing-list','staff-counter','cash-fan','owner-cta'],
 'f79e2737':['alarm-clock','coffee-hold','dumbbell-pushup','writing-list','writing-checklist','writing-review','battle-ropes','price-planner-cash','owner-cta'],
 'ff1240fe':['writing-list','alarm-coffee','dumbbell-stand','desk-laptop','writing-checklist','evening-writing','pullup','price-calc','owner-cta'],
 '69ef1798':['laptop-typing','coffee-routine-training-desk','idle-desk-drift','planner-desk','checklist-pen-writing','evening-writing-desk','battle-ropes','cash-planner-desk','owner-cta'],
}
# subclips consumed by composites (downloaded, never a beat slot themselves)
CANDIDATES=[7594021,7594023,6455330,4872864,4872888,7594027,4928368,4872887,6388397,5466775]
SOV_DELIVERABLES=['DAILY ROUTINE MAP','MORNING CHECKLIST','EVENING REVIEW','WEEKLY RESET']
if __name__=='__main__':
 for kind in ('cfb','sov'):
  pool=[b[2] for a in ADS if a['kind']==kind for b in a['beats'] if b[2]!='owner']
  print(kind,'clips',len(pool),'unique',len(set(pool)))
 for a in ADS:
  s=' '.join(b[0] for b in a['beats']); print(a['vid'],len(s.split()),s)
