'''-----------------------------------------Question1-------------------------------
Write a class in Python representing a tender specification.
It should have a title,contract duration and a dictionary of mandatory capability and skills requirements,value indicates the number of relevant employees required.
Write another class representing a contractor, with a name and a dictionary of declared workforce
capabilities and skills, similarly defined.
----------------------------------Question 2------------------------------------------
Write a function to match a contractor and a tender, returning whether the
contractor fulfils the requirements and could compete for the tender.
--------------------------------Question3--------------------------------------------
Write a function to match a list of contractors and a list of tenders, returning a
matrix of boolean indicators of suitability
---------------------------------Question4--------------------------------------------
Write a function to find a list of non‐overlapping contractor‐tender pairs in the
matrix returned by the previous function, (i.e. each contractor matching only one
tender and each tender matching only one contractor ).'''

class TenderSpecification:
    def __init__(self, title, contract_duration, requirements):
        self.title = title
        self.contract_duration = contract_duration
        self.requirements = requirements  # e.g. {"Python": 3, "Java": 2}

class Contractor:
    def __init__(self, name, declared_workforce):
        self.name = name
        self.declared_workforce = declared_workforce  # e.g. {"Python": 4, "Java": 2}

def match_contractor_to_tender(contractor, tender):
    for skill, required in tender.requirements.items():
        if contractor.declared_workforce.get(skill, 0) < required:
            return False
    return True

def match_contractors_to_tenders(contractors, tenders):
    suitability_matrix = []
    for contractor in contractors:
        row = []
        for tender in tenders:
            row.append(match_contractor_to_tender(contractor, tender))
        suitability_matrix.append(row)
    return suitability_matrix

def find_non_overlapping_pairs(suitability_matrix):
    pairs = []
    contractors_assigned = set()
    tenders_assigned = set()

    for i, row in enumerate(suitability_matrix):
        for j, is_suitable in enumerate(row):
            if is_suitable and i not in contractors_assigned and j not in tenders_assigned:
                pairs.append((i, j))
                contractors_assigned.add(i)
                tenders_assigned.add(j)
                break
    return pairs

def contractor_tender_matching(contractors, tenders):
    suitability_matrix = match_contractors_to_tenders(contractors, tenders)
    pairs = find_non_overlapping_pairs(suitability_matrix)
    return suitability_matrix, pairs

# Example usage:

# Create tender specifications
tender1 = TenderSpecification("Tender 1", 12, {"Python": 3, "Java": 2})
tender2 = TenderSpecification("Tender 2", 6, {"Python": 2})

# Create contractors
contractor1 = Contractor("Contractor A", {"Python": 4, "Java": 2})
contractor2 = Contractor("Contractor B", {"Python": 1, "Java": 3})

# List of contractors and tenders
contractors = [contractor1, contractor2]
tenders = [tender1, tender2]

# Call the main matching function
suitability_matrix, pairs = contractor_tender_matching(contractors, tenders)

# Print the results
print("Suitability Matrix:")
for row in suitability_matrix:
    print(row)

print("\nNon-overlapping Pairs:")
for pair in pairs:
    print(f"Contractor {contractors[pair[0]].name} matched with Tender {tenders[pair[1]].title}")
