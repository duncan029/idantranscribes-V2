# a simple perceptron

# we need, input,and output
# we solve the AND problem

X = [[0,0],
     [0,1],
     [1,0],
     [1,1]]
y = [0,0,0,1]

def __init__(self,learning_rate,epochs=10):
    self.rl = learning_rate
    self.epochs = epochs
def fit(self,X):
    self.weights = [0.0] * len(X[0])
    self.bias = [0.0]
    #we do weighted sum for all values in x
    for row in X:
        for value in row:
            W_sum = [w * x for w, x in zip(self.weights, X)] + self.bias
            