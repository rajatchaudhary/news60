from sports_media import *
rows=[dict(section=s,title=t,date=e.dt.datetime.now().astimezone().isoformat(),source="Fictional demo") for s,t in [
("Cricket","Harbour win the cup with a six off the final ball"),("Football","United fight back to reach the final")]]
scripts=["""Six runs needed. One ball left. And a packed ground on its feet. In this fictional cup final, Harbour needed a maximum to beat the visitors. The bowler went full, and the captain sent the ball straight over long on. Just two overs earlier, Harbour had lost three wickets in seven balls. But a pair of boundaries put the chase back on track, setting up a finish the home crowd will remember for years.""","""Over on the football pitch, United are through to the final after a remarkable comeback. Two goals down at half time, they brought a second striker off the bench. That move paid off almost immediately. A low cross from the right set up the first goal, and a header from a corner levelled the score. Then, deep into stoppage time, the substitute struck again. Three goals, one dramatic turnaround, and a place in Sunday's final."""]
if __name__=="__main__":
    print(len(" ".join(scripts).split()),flush=True)
    print(export(rows,scripts,next(iter(e.INDIA)),True,True,lambda s:print(s,flush=True)))
