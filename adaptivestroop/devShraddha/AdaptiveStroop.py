import sys
import random
from psychopy import core, visual, event
from psychopy.hardware import keyboard

#from RunFrames tutorial
from psychopy import prefs
prefs.hardware['audioLib']=['PTB']
prefs.hardware['audioLatencyMode']=3
from psychopy import core, visual, sound, event
import numpy as np
import pandas as pd
import sys
sys.path.insert(0, 'E:/lib/data6')
import expLib61 as el


#Setting refresh rate and clock
#Screen refreshes every 1/165 seconds = 6.06 ms
refreshRate=165
trialClock=core.Clock()
dbConf = el.beta
expName = "AStroop"
refreshRate = 165
seed = random.randint(0,1000)
el.setRefreshRate(refreshRate)
pool = 3
# [pid, sid, _] = el.startExp(expName, dbConf, pool, lockBox=True, refreshRate=refreshRate)


#making a window to display stuff
#, size=(1000, 1000)
win=visual.Window(units= "pix", size=(1920, 1080), color=[-1,-1,-1], fullscr = False)

#variable for if the participant answers right. It will change to 1 or 0 after a trial
Correct = 3

number_of_trials= 10
all_trial_conds= [2]* (number_of_trials//2) + [2]* (number_of_trials//2)
random.shuffle(all_trial_conds)


    #Starting text shows. press a key to continue
text = visual.TextStim(win,"Welcome to the experiment! Press key to start trial. (I will put in instructions and practice later)", height = 40, pos = (0,-100))
text.draw()
win.flip()
event.waitKeys()

#Function to run the actual trial
def run_trial(cond, x):
    

    global Correct

    #Possible responses the participant can have
    list_letters = ["A","S","D","F","G", "H", "J", "K", "L"]
    
    #Letters that the stimulus will show in the top boxes
    rand_letters = random.sample(list_letters,4)
   
    #Setting the rectangles to show imperitive and stimulus
    #old: x_close was +/-104, y_close was 183. x_far was +/- 283 and y_far was 286
    #old2: x_close was 122, y close was 296. x_far was 296. y_far was 122
    #NOTE: the old one was too far up. needed to shift down 100 pixels
    #old center rectangle used to be -100
    x_close = 230
    y_close = 554 -200
    x_far = 544
    y_far = 230 - 200
    center = (0,-200)
    center_rectangle = visual.Rect(win, width = 100, height=100, fillColor = 'black', lineColor = 'white', lineWidth = 4, pos = center)
    rectangle1 = visual.Rect(win, width=100, height=100, fillColor = 'black', lineColor = 'white', lineWidth = 4, pos= (-x_far,y_far))
    rectangle2 = visual.Rect(win, width=100, height=100, fillColor = 'black', lineColor = 'white', lineWidth = 4, pos=(-x_close, y_close))
    rectangle3 = visual.Rect(win, width=100, height=100, fillColor = 'black', lineColor = 'white', lineWidth = 4, pos=(x_far, y_far))
    rectangle4 = visual.Rect(win, width=100, height=100, fillColor = 'black', lineColor = 'white', lineWidth = 4, pos =(x_close, y_close))
    rectangles = [rectangle1, rectangle2, rectangle3, rectangle4, center_rectangle]
    
    #Setting labels to put above each box to indicate which one corresponds to some number of digits in the imperitive
    label1 = visual.TextStim(win,"ONE", height = 40, pos = (-x_far, y_far + 100))
    label2 = visual.TextStim(win,"TWO", height = 40, pos = (-x_close, y_close + 100))
    label3 = visual.TextStim(win,"FOUR", height = 40, pos = (x_far, y_far + 100))
    label4 = visual.TextStim(win,"THREE", height = 40, pos = (x_close,y_close + 100))
    labels = [label1, label2, label3,label4]
    
    
    #If congruent, make and draw a number with the same amount of digits as the number shown
    if cond == 1:
        rand_num = random.randint(1,4)
        mult_num = rand_num
        number = visual.TextStim(win, str(rand_num) * (rand_num), height= 40, color=[1,1,1], pos = center)
        number.draw()
        
    #If incongruent, make and draw a random number with a number that does NOT have the same number of digits 
    if cond ==2:
        
        rand_num = (random.randint(1,4))
        mult_num_option = [1,2,3,4]
        mult_num_option.remove(rand_num)
        mult_num = random.choice(mult_num_option)
        number = visual.TextStim(win, str(rand_num) * mult_num, height= 40, color=[1,1,1], pos = center)
        number.draw()
    
    
    
    
    letter1 = visual.TextStim(win, rand_letters[0],height= 40, color='white', pos = (-x_far, y_far))
    letter2 = visual.TextStim(win, rand_letters[1],height= 40, color='white', pos = (-x_close, y_close))
    letter3 = visual.TextStim(win, rand_letters[2],height= 40, color='white', pos = (x_close, y_close))
    letter4 = visual.TextStim(win, rand_letters[3],height= 40, color='white', pos = (x_far,y_far))
    letters = [letter1, letter2, letter3, letter4]

    ### Feedback sounds ##
    correctSound1 = sound.Sound(800, secs=0.15)
    correctSound2 = sound.Sound(1200, secs=0.15)
    errorSound1 = sound.Sound(500, secs=0.30)
    errorSound2 = sound.Sound(375, secs=0.30)
    
    correct_answer = rand_letters[mult_num-1]
    
    
    frames = []
    #We are changing the third one. The last five are masks
    #second number used to be 30
    #changing third number from 20 to 15
    frameDurations=  [100, 20, x, 3, 1, 1, 1, 1, 1]     
    #frameDurations=  [1000, 2000, 1000, 1000, 5000, 5, 5, 5, 5] 
    
    frames.append(visual.BufferImageStim(win,stim = rectangles + labels))
    frames.append(visual.BufferImageStim(win, stim= rectangles + labels + [number]))
    frames.append(visual.BufferImageStim(win, stim= rectangles + labels))
    frames.append(visual.BufferImageStim(win,stim= rectangles + labels + letters))
    
    #No 
    for i in [" ", " ", " ", " ", " "]:
            frames.append(visual.BufferImageStim(win, stim= rectangles + [visual.TextStim(win, i,color=[1,1,1], height= 40, pos = (-x_far, y_far)), 
                                                                          visual.TextStim(win, i, color=[1,1,1], height= 40, pos = (-x_close, y_close)),
                                                                          visual.TextStim(win, i, color=[1,1,1], height= 40,  pos = (x_far, y_far)),
                                                                          visual.TextStim(win, i, color=[1,1,1], height= 40, pos = (x_close, y_close))]))
    
    
    stamps=el.runFrames(win,frames,frameDurations,trialClock)
    
    prompt = visual.TextStim(win, "enter response",height= 40, color=[-1,-1,-1], pos = (0,-100))
    prompt.draw()
    win.flip()
    
    keys = event.waitKeys(keyList=[l.lower() for l in list_letters])
    
    print(keys)
    
   # if cond == 1:
   #     Condition_text = visual.TextStim(win,"congruent", height= 40, color=[1,1,1], pos = (0,-160))
   # elif cond ==2:
   #     Condition_text = visual.TextStim(win,"incongruent", height= 40, color=[1,1,1], pos = (0,-160))
   # Condition_text.draw()
        
    if correct_answer.lower() in keys:
        correct_text =  visual.TextStim(win, "Correct!",height= 40, color=[0,1,0], pos = (0,-100))
        correct_text.draw()
        Correct = 1
        correctSound1.play()
        core.wait(0.1)
        correctSound2.play()

       
    else:
        wrong_text = visual.TextStim(win, "Incorrect",height= 40, color=[1,0,0], pos = (0,-100))
        wrong_text.draw()
        Correct = 0
        errorSound1.play()
        core.wait(0.1)
        errorSound2.play()
      

    
    win.flip()
    core.wait(0.5)
    
    return {
        'congruency': 'congruent' if cond ==1 else 'incongruent',
        'correct': 'correct' if Correct==1 else 'incorrect',
        'wait_time': x}
    
    #print("Difference Between Time Stamps:\n",np.diff(stamps),"\n")
    #print("Difference Between Frames:\n",el.actualFrameDurations(frameDurations,stamps))


#time the numbers stay on screen
#use 30 for a normal trial. use 100 for easy
wait_time = 60
Congruent_wait = 30
Incongruent_wait = 30 


Congruent_counter = 0
Incongruent_counter = 0
increment = 5

results = []


for trial,  cond in enumerate(all_trial_conds):
    
    wait_used = Congruent_wait if cond ==1 else Incongruent_wait
    result = run_trial(cond, wait_used)
    

    
    
    
    if 'escape' in event.getKeys():
        print("Experiment aborted by user.")
        break
        win.close()
        
    #stiarcase for congruent    
    if cond == 1:

        if (Correct == 1)&(Congruent_counter== 0):
            Congruent_counter += 1
    
        elif (Correct ==1) & (Congruent_counter == 1):
            Congruent_wait = Congruent_wait - increment
            Congruent_counter = 0
    
        elif Correct == 0:
            Congruent_wait += increment
            Congruent_counter = 0
            
            
       # print("Congruent: wait time: " + str(Congruent_wait) + ". Correct? " + str(Correct) + ". counter: " + str(Congruent_counter))
            
    if cond == 2:
        if (Correct ==1) & (Incongruent_counter == 0):
            Incongruent_counter +=1
        elif (Correct==1) & (Incongruent_counter ==1):
            Incongruent_wait = Incongruent_wait - increment
            Incongruent_counter = 0
        elif Correct == 0:
            Incongruent_wait += increment
            Incongruent_counter = 0
            
        #print("Incongruent: wait time: " + str(Incongruent_wait) + ". Correct? " + str(Correct) + ". counter: " + str(Incongruent_counter))

    result['trial'] = trial +1
    result['congruent_counter'] = Congruent_counter
    result['incongruent_counter'] = Incongruent_counter
    result['next_congruent_wait'] = Congruent_wait
    result['next_incongruent_wait']= Incongruent_wait
    results.append(result)
    
df = pd.DataFrame(results)
print(df)
# df.to_csv(f'Data/{pid}_{sid}.csv', index=False)


win.close()
BG_COLOR = [-0.85, -0.85, -0.85]
'''
concern_win = visual.Window(fullscr=True, color=BG_COLOR, units="pix", allowGUI=False)
resX, resY = concern_win.size
concern = el.getConcern(concern_win)
concern_win.close()
el.stopExp(sid, refreshRate, resX, resY, seed, dbConf, concern)
'''
core.quit()



