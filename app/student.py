
# Digital Introduction Card

# Get details from the user
name = input("Enter your name: ")
age = int(input("Enter your age: "))
city = input("Enter your city: ")
language = input("Enter your favourite programming language: ")

# Calculate age after 5 years
future_age = age + 5

# Count the characters in the name (including spaces)
name_length = len(name)

# Print the introduction card
print("=" * 40)
print("       DIGITAL INTRODUCTION CARD")
print("=" * 40)

print(f"Name                  : {name}")
print(f"Age                   : {age}")
print(f"City                  : {city}")
print(f"Favourite Language    : {language}")

print("-" * 40)

print(f"Age after 5 years     : {future_age}")
print(f"Characters in name    : {name_length}")

print("=" * 40)
