# Test 1: Example 1 - Expected output: 5
echo "Test 1 (expected: 5):"
echo "5
1 3 1 1 4" | python solution.py

# Test 2: Example 2 - Expected output: 4
echo "Test 2 (expected: 4):"
echo "5
1 3 2 1 4" | python solution.py

# Test 3: Example 3 - Expected output: 0
echo "Test 3 (expected: 0):"
echo "3
4 1 2" | python solution.py

# Test 4: All equal elements - Expected output: 2
echo "Test 4 (expected: 2):"
echo "3
2 2 2" | python solution.py

# Test 5: Single element - Expected output: 0
echo "Test 5 (expected: 0):"
echo "1
5" | python solution.py

# Test 6: Two elements - Expected output: 0
echo "Test 6 (expected: 0):"
echo "2
3 3" | python solution.py

# Test 7: Six equal elements - Expected output: 2
echo "Test 7 (expected: 2):"
echo "6
1 1 1 1 1 1" | python solution.py

# Test 8: Minimum fallback (a = c = 0) - Expected output: 0
echo "Test 8 (expected: 0):"
echo "3
1 2 3" | python solution.py