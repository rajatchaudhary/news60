from engine import *
sample = """What if your next library book came to you on a bus? In Pine Harbour, that's exactly what's about to happen. Starting Monday, a bright blue electric bus will bring nearly a thousand books to five neighbourhoods every week. And here's the clever part. You can pick a book online tonight, then collect it at your stop tomorrow. No trip across town. No hunting through shelves. Looking for a mystery, a cookbook, or a bedtime story? All three could arrive on the same bus. The first route links the train station, two schools, and a community centre. Don't have a library card? Volunteers on board can sign you up in minutes. And on Saturday mornings, there's a special stop at the farmers market. While parents shop, kids can climb aboard for story time. The town is giving the bus three months to prove itself. After that, readers get to help pick the next stops. So, if this bus came to your street, what would you borrow first?"""
if __name__ == "__main__":
    p=render(dict(section="Fictional demo",source="Sample only",date=dt.datetime.now().isoformat()),sample)
    print(p)
    print(subprocess.run([FF,'-i',str(p)],capture_output=True).stderr.decode()[-950:])
    run(FF,'-loglevel','error','-ss','30','-i',str(p),'-frames:v','1','-vf','scale=270:480','-y','preview.png')
