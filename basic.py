#Rate each movie 0-10 on :[action,romance,comedy]
die_hard = [9,1,2]
notebook = [1,9,2]
deadpool = [8,3,8]
print("Die Hard as numbers:",die_hard)
import  numpy as np
die_hard = np.array([9,1,2])
notebook = np.array([1,9,2])
print(die_hard)
print("Add them:",die_hard+notebook)
a = np.array([9,1,2])
b = np.array([8,3,8])
c = np.array([1,9,2])
multiplied =a*b
print("Multiplied:",multiplied)
print("Summed:",multiplied.sum())
movies ={
    "Die hard":np.array([9,1,2]),
    "Notebook":np.array([1,9,2]),
    "Deadpool":np.array([8,3,8]),
    "Toy Story":np.array([3,4,9]),
}
for title in movies:
    print(title,"->",movies[title])
print("Die Hard.deadpool:",np.dot(a,b))
print("Die Hard.Notebook:",np.dot(a,c))
def similarity(a,b):
  return np.dot(a,b)
print(similarity(movies["Die hard"],movies["Deadpool"]))
chosen = "Die hard"
for title in movies:
    score = similarity(movies[chosen],movies[title])
    print(title,"similarity:",score)
def recommend(chosen,how_many=3):
    scores =[]
    for title in movies:
        if title == chosen:
            continue
        s = similarity(movies[chosen],movies[title])
        scores.append((title,s))
    scores.sort(key=lambda pair:pair[1],reverse=True)
    return scores[:how_many]
print(recommend("Die hard"))
print("Movies I know:",list(movies.keys()))
while True:
    choice = input("Tell me a movie you like(or bye):")
    if choice == "bye":
        break
    if choice not in movies:
        print("I don't know that one. Try one from the title.")
        continue
    print("Because you like",choice,"you might enjoy:")
    for title,scores in recommend(choice):
        print(" -",title)
        import numpy as np
        small = np.array([1,1,1])
        big = np.array([10,10,10])
        same_taste = np.array([2,2,2])
        print("dot(small,same):",np.dot(small,same_taste))
        print("dot(big,same):",np.dot(big,same_taste))
def cosine_similarity(a,b):
    return np.dot(a.b)/(np.linalg.norm(a)*np.linalg.norm(b))
        
        