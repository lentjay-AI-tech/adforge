# v12 cure (Thelma v11 82-87): literal alarm/till/US-currency clips, same-action cap2,
# gaze-off in-scene thumb bases. Beats: beats (text, literal_visual_noun, clip_id_or_'owner', ui_or_None)
# Clip pools are per-variant and disjoint across all 3 variants per product
# (zero reuse). Every clip frame was visually verified literal for its beat:
# no skincare, no supermarket aisle, no bed. Final beat = owner + product + link.
ADS=[
 dict(job='job-1798467216722',vid='5f5cf3e2',kind='cfb',thumb='(THE LEAK\nHAS A NAME)',base='bases/cfb-5f5cf3e2-v12.jpg',beats=[
  ("The leak has a name, and your competitor already fixed it.",'counter leak',13737109,None),
  ("Cards tap at the counter, but the till stays short.",'till register counter',9046233,None),
  ("Payroll is due Friday, so count the cash honestly.",'cash calculator',5466777,None),
  ("The Closed for Business Scorecard checks your register first.",'register',13736683,'REGISTER CHECK'),
  ("Then it scores every category in your shop, plainly.",'shop shelves',5707938,'SCORE BY CATEGORY'),
  ("It ranks your fixes in a notebook payoff list.",'notebook calculator',5466767,'RANKED FIX LIST'),
  ("At the counter, serve the first fix today.",'counter customer',9046238,'FIRST MOVE: TODAY'),
  ("Tap a card, run it free, in minutes not months.",'card terminal',5240825,None),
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
  ("Fix order is everything at this counter, starting now.",'counter tablet',9046255,None),
  ("Most owners rearrange the shop, not the costly leak.",'clothing shop',5707918,None),
  ("Meanwhile payroll cash keeps leaving, week after week.",'cash calculator dollars',5466768,None),
  ("The Closed for Business Scorecard checks the register first.",'cafe counter register',9046237,'REGISTER CHECK'),
  ("It scores every category, from shelves to clothing racks.",'clothing rack shop',5707919,'SCORE BY CATEGORY'),
  ("Then it ranks fixes by payoff on the calculator.",'calculator notebook',5466766,'RANKED FIX LIST'),
  ("Start at the counter today. One move, then next.",'shop counter staff',5707939,'FIRST MOVE: TODAY'),
  ("Free, fast, and specific. Count the cash yourself.",'cash fan',5466773,None),
  ("Tap the link below for the free Closed for Business Scorecard.",'owner','owner',None)]),
 dict(job='job-1798549369177',vid='f79e2737',kind='sov',thumb='(DRIFT\nENDS HERE)',base='bases/sov-f79e2737.jpg',beats=[
  ("Drift ends here, starting when that alarm clock rings.",'alarm clock',7594018,None),
  ("Morning coffee first, then a plan, not a scroll.",'morning coffee',7594017,None),
  ("Training skipped again is drift you can measure.",'dumbbell training',6455340,None),
  ("The Sovereign System: a Daily Routine Map for every day.",'daily routine map notebook',4872863,'DAILY ROUTINE MAP'),
  ("A Morning Checklist you write before the day starts.",'morning checklist coffee',7594020,'MORNING CHECKLIST'),
  ("An Evening Review, written at the desk, closes it.",'desk writing review',4928384,'EVENING REVIEW'),
  ("A Weekly Reset, like training, corrects course early.",'battle ropes training',6388406,'WEEKLY RESET'),
  ("All four deliverables, one planner system, $299 total.",'planner price total',5466780,'$299 TOTAL'),
  ("Tap the link below to get The Sovereign System for $299.",'owner','owner',None)]),
 dict(job='job-1798549369177',vid='ff1240fe',kind='sov',thumb='(YOUR DAY\nNEEDS A SYSTEM)',base='bases/sov-ff1240fe-v12.jpg',beats=[
  ("Your day needs a system, written in this notebook.",'notebook writing',4872859,None),
  ("Morning coffee poured, alarm answered, day starts ahead.",'alarm clock coffee','plate:alarm-coffee',None),
  ("No routine, no training, no review. Just reaction.",'dumbbell training',6388424,None),
  ("The Sovereign System maps your desk day, hour by hour.",'desk laptop notebook',4872866,'DAILY ROUTINE MAP'),
  ("Morning Checklist in the notebook, before anything else.",'notebook checklist',4928368,'MORNING CHECKLIST'),
  ("Evening Review at the desk, honest and written.",'desk review',4928375,'EVENING REVIEW'),
  ("Weekly Reset, hard as training, before drift compounds.",'pull-up training',6388430,'WEEKLY RESET'),
  ("All four deliverables at your desk, $299 total.",'desk price total',5466772,'$299 TOTAL'),
  ("Tap the link below to get The Sovereign System for $299.",'owner','owner',None)]),
 dict(job='job-1798549369177',vid='69ef1798',kind='sov',thumb='(ORDER YOUR\nDAY FIRST)',base='bases/sov-69ef1798-v12.jpg',beats=[
  ("Order your day first, at the laptop, before reaction.",'laptop desk',4928380,None),
  ("Morning coffee, then routine, then training, then desk.",'coffee mug morning',7594021,None),
  ("Skip the order and drift fills the gym gap.",'gym dumbbells',6455339,None),
  ("The Sovereign System maps that order at your desk daily.",'desk notebook',4872862,'DAILY ROUTINE MAP'),
  ("Morning Checklist opens the notebook. Every single day.",'notebook checklist',4872875,'MORNING CHECKLIST'),
  ("Evening Review closes the laptop day, in writing.",'desk laptop review',4928386,'EVENING REVIEW'),
  ("Weekly Reset fixes the weak spot, like battle ropes.",'battle ropes training',6388397,'WEEKLY RESET'),
  ("Four deliverables, one desk system, one price: $299.",'calculator price dollars',6266261,'$299 TOTAL'),
  ("Tap the link below to get The Sovereign System for $299.",'owner','owner',None)]),
]
ACTIONS={
 '5f5cf3e2':['counter-serve','till-open','cash-count','register-check','shelves-browse','writing-list','counter-serve','card-tap','owner-cta'],
 'e5344551':['counter-serve','till-open','calculator-keys','register-check','shelves-browse','writing-list','staff-shelves','cash-count','owner-cta'],
 '33034412':['counter-tablet','clothing-browse','cash-count','register-check','clothing-browse','writing-list','staff-counter','cash-fan','owner-cta'],
 'f79e2737':['alarm-clock','coffee-hold','dumbbell-pushup','writing-list','morning-coffee','writing-list','battle-ropes','price-calc','owner-cta'],
 'ff1240fe':['writing-list','alarm-coffee','dumbbell-stand','desk-laptop','writing-list','evening-close','pullup','price-calc','owner-cta'],
 '69ef1798':['laptop-typing','coffee-pour','gym-walk','desk-notebook','writing-list','evening-close','battle-ropes','price-calc','owner-cta'],
}
CANDIDATES=[7594026,7594027,7594028,7594029,7594030,7594031,7594032,4872878,4872879,4872880,4872881,4872882,4928393,4928394,4928395,4928396,9046235,9046232,13736684,13736682,13737110,13737108,5466779,5466774,5466771,5466770,5466769,7594023,7594024,7594016,7594015,4928389,4928392,4872874,4872876,5466781,5466782,5707921,5707915,5707914,5707939]
SOV_DELIVERABLES=['DAILY ROUTINE MAP','MORNING CHECKLIST','EVENING REVIEW','WEEKLY RESET']
if __name__=='__main__':
 for kind in ('cfb','sov'):
  pool=[b[2] for a in ADS if a['kind']==kind for b in a['beats'] if b[2]!='owner']
  print(kind,'clips',len(pool),'unique',len(set(pool)))
 for a in ADS:
  s=' '.join(b[0] for b in a['beats']); print(a['vid'],len(s.split()),s)
