
from functools import lru_cache
import re
import ast

# ============================================================
# Back compatibility
# ============================================================

def comb(n, k):
    """Calculate binomial coefficient n choose k."""
    if k < 0 or k > n:
        return 0

    k = min(k, n - k)

    result = 1

    for i in range(1, k + 1):
        result = result * (n - i + 1) // i

    return result

# ============================================================
# CONFIGURATION
# ============================================================

ATOMS = tuple(range(8))
ATOM_NAMES = "NRFELWAD"

# Canonical IDs use:
# bit_length:hexadecimal_payload
#
# Example:
# 3:2 means binary 001
#
# Bits are packed from left to right and padded on the RIGHT.
# The padding is not part of the actual bitstring.


# ============================================================
# PART 1: ID NORMALIZATION
# ============================================================

def int_to_bits(value):
    """Convert a non-negative integer ID into its unique bitstring."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("ID must be an integer")

    if value < 0:
        raise ValueError("ID cannot be negative")

    return bin(value + 1)[3:]


def bits_to_int(bits):
    """Convert a bitstring into its unique non-negative integer ID."""
    if not isinstance(bits, str):
        raise TypeError("Bitstring must be a string")

    if any(c not in "01" for c in bits):
        raise ValueError("Bitstring can only contain 0 and 1")

    return int("1" + bits, 2) - 1


def bits_to_hex(bits):
    """Pack a bitstring into hexadecimal, padding on the right."""
    if not bits:
        return ""

    padded = bits + "0" * ((-len(bits)) % 4)

    width = len(padded) // 4

    return format(int(padded, 2), f"0{width}x")


def hex_to_bits(payload, length):
    """Unpack hexadecimal using an explicitly supplied bit length."""
    if not isinstance(length, int) or length < 0:
        raise ValueError("Invalid bit length")

    if not re.fullmatch(r"[0-9a-fA-F]*", payload):
        raise ValueError("Invalid hexadecimal payload")

    expected = (length + 3) // 4

    if len(payload) != expected:
        raise ValueError("Hex payload has incorrect length")

    if length == 0:
        if payload:
            raise ValueError("Empty bitstring must have empty payload")
        return ""

    value = int(payload, 16)
    bits = format(value, f"0{expected * 4}b")

    actual = bits[:length]
    padding = bits[length:]

    if any(c != "0" for c in padding):
        raise ValueError("Non-zero padding bits")

    return actual


def normalize(value):
    """
    Convert an ID in various formats into canonical form.

    Accepted:
        123         Integer ID
        "123"       Decimal integer ID
        "0x7b"      Hexadecimal integer ID
        "hex:7b"    Hexadecimal integer ID
        "0b101"     Raw bitstring
        "bin:101"   Raw bitstring
        "101:28"    Canonical representation

    Returns:
        "bit_length:hex_payload"
    """

    # Integer ID
    if isinstance(value, int) and not isinstance(value, bool):
        if value < 0:
            raise ValueError("ID cannot be negative")

        bits = int_to_bits(value)
        return f"{len(bits)}:{bits_to_hex(bits)}"

    if not isinstance(value, str):
        raise TypeError("Unsupported ID format")

    value = value.strip().lower().replace("_", "")

    # Canonical representation
    match = re.fullmatch(r"(\d+):([0-9a-f]*)", value)

    if match:
        length = int(match.group(1))
        payload = match.group(2)

        bits = hex_to_bits(payload, length)

        return f"{length}:{bits_to_hex(bits)}"

    # Explicit binary representation
    if value.startswith("0b"):
        bits = value[2:]

        bits_to_int(bits)
        return f"{len(bits)}:{bits_to_hex(bits)}"

    if value.startswith("bin:"):
        bits = value[4:]

        bits_to_int(bits)
        return f"{len(bits)}:{bits_to_hex(bits)}"

    # Explicit hexadecimal integer
    if value.startswith("0x"):
        number = int(value[2:], 16)

        return normalize(number)

    if value.startswith("hex:"):
        number = int(value[4:], 16)

        return normalize(number)

    # Decimal integer
    if re.fullmatch(r"\d+", value):
        return normalize(int(value))

    raise ValueError(f"Unrecognized ID format: {value}")


def id_to_int(value):
    """Convert any accepted ID representation into an integer."""
    canonical = normalize(value)

    length, payload = canonical.split(":", 1)

    bits = hex_to_bits(payload, int(length))

    return bits_to_int(bits)


def id_to_bits(value):
    """Return the actual bitstring represented by an ID."""
    return int_to_bits(id_to_int(value))


# ============================================================
# PART 2: TREE FORMALIZATION
# ============================================================

class Atom:
    """
    Optional helper for explicitly identifying an atomic value.

    Atom("A") is atom 0.
    Atom(0) is also atom 0.
    """

    def __init__(self, value):
        self.value = atom_value(value)


def atom_value(value):
    """Convert an atom label or index into an integer 0..7."""

    if isinstance(value, Atom):
        return value.value

    if isinstance(value, bool):
        raise ValueError("Boolean values are not atoms")

    if isinstance(value, int):
        if 0 <= value <= 7:
            return value

        raise ValueError(f"Invalid atom: {value}")

    if isinstance(value, str):
        value = value.strip().upper()

        for index, name in enumerate(ATOM_NAMES):
            if value.upper() == name.upper():
                return index

        if value.isdigit() and 0 <= int(value) <= 7:
            return int(value)

    raise ValueError(f"Invalid atom: {value}")


def parse_tree_string(source):
    """
    Parse strings such as:

        A
        {A,B}
        {A,{B,C}}
        [A, [B,C]]

    Supports braces, brackets and parentheses.
    """

    escaped_atoms = "".join(
        re.escape(name) for name in ATOM_NAMES
    )

    atom_pattern = f'[{escaped_atoms}]'

    token_pattern = re.compile(
        rf'\s*(\{{|\}}|\[|\]|\(|\)|,|'
        rf'"{atom_pattern}"|'
        rf"'{atom_pattern}'|"
        rf'{atom_pattern})',
        re.IGNORECASE
    )

    tokens = []
    position = 0

    while position < len(source):
        if source[position:].strip() == "":
            break

        match = token_pattern.match(source, position)

        if not match:
            raise ValueError(
                f"Invalid tree syntax at position {position}"
            )

        tokens.append(match.group(1))
        position = match.end()

    index = 0

    def parse_node():
        nonlocal index

        if index >= len(tokens):
            raise ValueError("Unexpected end of tree")

        token = tokens[index]

        # Atomic value
        if token not in ("{", "[", "("):
            index += 1

            if token.startswith(("'", '"')):
                token = token[1:-1]

            return atom_value(token)

        # Collection
        closing = {
            "{": "}",
            "[": "]",
            "(": ")"
        }[token]

        index += 1

        children = []

        if index < len(tokens) and tokens[index] == closing:
            index += 1
            raise ValueError("Empty sets are not valid trees")

        while True:
            children.append(parse_node())

            if index >= len(tokens):
                raise ValueError("Missing closing delimiter")

            if tokens[index] == closing:
                index += 1
                break

            if tokens[index] != ",":
                raise ValueError("Expected comma")

            index += 1

        return formalize(children)

    result = parse_node()

    if index != len(tokens):
        raise ValueError("Unexpected trailing content")

    return result


def formalize(tree):
    """
    Convert an explicit tree representation into canonical form.

    Canonical representation:
        int                 -> atom
        frozenset           -> unordered set of children

    Accepted:
        int
        Atom
        "A"
        "{A,B}"
        "{A,{B,C}}"
        list
        tuple
        set
        frozenset
        dictionaries with a 'children' key
        objects exposing tolist() (e.g. NumPy arrays)

    Duplicate children are rejected.
    Single-child and empty sets are rejected.
    """

    if isinstance(tree, Atom):
        return tree.value

    if isinstance(tree, bool):
        raise ValueError("Boolean values are not valid atoms")

    if isinstance(tree, int):
        return atom_value(tree)

    if isinstance(tree, str):
        return parse_tree_string(tree)

    if isinstance(tree, dict):
        if set(tree.keys()) != {"children"}:
            raise ValueError(
                "Dictionary representation must contain only 'children'"
            )

        tree = tree["children"]

    elif hasattr(tree, "tolist") and callable(tree.tolist):
        tree = tree.tolist()

    if isinstance(tree, (list, tuple, set, frozenset)):
        children = [formalize(child) for child in tree]

        if len(children) < 2:
            raise ValueError(
                "Every internal node must have at least 2 children"
            )

        if len(set(children)) != len(children):
            raise ValueError("Duplicate children are not allowed")

        return frozenset(children)

    raise TypeError(f"Unsupported tree representation: {type(tree)}")


def tree_to_string(tree):
    """Human-readable representation of a canonical tree."""

    if isinstance(tree, int):
        return ATOM_NAMES[tree]

    children = sorted(
        tree,
        key=lambda child: (leaf_count(child), repr(child))
    )

    return "{" + ", ".join(
        tree_to_string(child) for child in children
    ) + "}"


# ============================================================
# PART 3: LEAF COUNTS AND COMBINATORIAL ENUMERATION
# ============================================================

@lru_cache(maxsize=None)
def leaf_count(tree):
    """Return the number of atomic leaves in a canonical tree."""

    if isinstance(tree, int):
        return 1

    return sum(leaf_count(child) for child in tree)


@lru_cache(maxsize=None)
def base(n):
    """
    First global ID belonging to trees with n leaves.

    base(1) = 0
    base(2) = 8
    base(3) = 36
    """

    if n < 1:
        raise ValueError("Leaf count must be positive")

    return sum(count(k) for k in range(1, n))


def multiplicity_vectors(n):
    """
    Generate all valid integer partitions of n.

    Each vector represents:

        (m1, m2, ..., m[n-1])

    where mk is the number of children with k leaves.

    Vectors are generated lexicographically.
    """

    limits = [count(k) for k in range(1, n)]

    def generate(k, remaining, selected):
        if k == n:
            if remaining == 0 and sum(selected) >= 2:
                yield tuple(selected)
            return

        maximum = min(limits[k - 1], remaining // k)

        for amount in range(maximum + 1):
            selected.append(amount)

            yield from generate(
                k + 1,
                remaining - amount * k,
                selected
            )

            selected.pop()

    yield from generate(1, n, [])


def partition_size(vector):
    """
    Number of possible child subsets represented by a partition.
    """

    result = 1

    for k, amount in enumerate(vector, start=1):
        if amount:
            result *= comb(count(k), amount)

    return result


@lru_cache(maxsize=None)
def count(n):
    """
    Number of valid trees containing exactly n leaves.

    Uses integer partitions and binomial coefficients.
    Does not generate actual trees.
    """

    if n < 1:
        return 0

    if n == 1:
        return 8

    return sum(
        partition_size(vector)
        for vector in multiplicity_vectors(n)
    )


# ============================================================
# PART 4: COMBINATORIAL RANKING
# ============================================================

def combination_rank(indices, total):
    """
    Lexicographic rank of a combination.

    Example:
        combination_rank([1, 3], 5)

    Ranks combinations in ascending lexicographic order.
    """

    indices = list(indices)
    amount = len(indices)

    if amount > total:
        raise ValueError("Invalid combination size")

    if any(
        not isinstance(x, int) or x < 0 or x >= total
        for x in indices
    ):
        raise ValueError("Combination index out of range")

    if indices != sorted(set(indices)):
        raise ValueError("Indices must be sorted and unique")

    rank = 0
    previous = -1

    for position, selected in enumerate(indices):
        remaining = amount - position - 1

        for candidate in range(previous + 1, selected):
            rank += comb(
                total - candidate - 1,
                remaining
            )

        previous = selected

    return rank


def combination_unrank(rank, total, amount):
    """Inverse of combination_rank."""

    maximum = comb(total, amount)

    if not 0 <= rank < maximum:
        raise ValueError("Combination rank out of range")

    result = []
    previous = -1

    for position in range(amount):
        remaining = amount - position - 1

        for candidate in range(
            previous + 1,
            total - remaining
        ):
            possibilities = comb(
                total - candidate - 1,
                remaining
            )

            if rank < possibilities:
                result.append(candidate)
                previous = candidate
                break

            rank -= possibilities

    return result


# ============================================================
# PART 5: TREE ENCODING
# ============================================================

def encode_int(tree):
    """
    Encode a canonical tree into a consecutive integer ID.

    Children are grouped by leaf count.
    Each group is ranked combinatorially.
    """

    if isinstance(tree, int):
        return tree

    n = leaf_count(tree)

    groups = {
        k: []
        for k in range(1, n)
    }

    for child in tree:
        k = leaf_count(child)

        child_id = encode_int(child)

        local_rank = child_id - base(k)

        groups[k].append(local_rank)

    for k in groups:
        groups[k].sort()

    target = tuple(
        len(groups[k])
        for k in range(1, n)
    )

    partition_offset = 0

    for vector in multiplicity_vectors(n):

        size = partition_size(vector)

        if vector == target:
            break

        partition_offset += size

    else:
        raise ValueError("Invalid tree partition")

    # Rank combinations within each leaf-count group.
    combination_ranks = []
    radices = []

    for k, amount in enumerate(target, start=1):
        if amount == 0:
            continue

        rank = combination_rank(
            groups[k],
            count(k)
        )

        combination_ranks.append(rank)
        radices.append(comb(count(k), amount))

    # Mixed-radix encoding.
    local_rank = 0

    for rank, radix in zip(combination_ranks, radices):
        local_rank = local_rank * radix + rank

    return base(n) + partition_offset + local_rank


def encode(tree):
    """
    Encode any supported explicit tree representation.

    Returns the canonical ID string.
    """

    canonical_tree = formalize(tree)

    integer_id = encode_int(canonical_tree)

    return normalize(integer_id)


# ============================================================
# PART 6: TREE DECODING
# ============================================================

def find_leaf_count(integer_id):
    """Find which leaf-count interval contains an integer ID."""

    if integer_id < 8:
        return 1

    n = 2

    while True:
        start = base(n)
        end = start + count(n)

        if start <= integer_id < end:
            return n

        n += 1


def decode_int(integer_id):
    """Decode a non-negative integer into its canonical tree."""

    if not isinstance(integer_id, int) or integer_id < 0:
        raise ValueError("Invalid integer ID")

    # Atomic values
    if integer_id < 8:
        return integer_id

    n = find_leaf_count(integer_id)

    local_rank = integer_id - base(n)

    # Find the partition containing this rank.
    partition_offset = 0
    selected_vector = None
    partition_rank = None

    for vector in multiplicity_vectors(n):

        size = partition_size(vector)

        if local_rank < partition_offset + size:
            selected_vector = vector
            partition_rank = local_rank - partition_offset
            break

        partition_offset += size

    if selected_vector is None:
        raise ValueError("Could not identify tree partition")

    # Determine the individual combination ranks.
    radices = []

    for k, amount in enumerate(selected_vector, start=1):
        if amount:
            radices.append(comb(count(k), amount))

    combination_ranks = [0] * len(radices)

    # Reverse mixed-radix conversion.
    remaining = partition_rank

    for i in range(len(radices) - 1, -1, -1):
        combination_ranks[i] = remaining % radices[i]
        remaining //= radices[i]

    # Reconstruct the children.
    children = set()
    group_index = 0

    for k, amount in enumerate(selected_vector, start=1):

        if amount == 0:
            continue

        selected_ranks = combination_unrank(
            combination_ranks[group_index],
            count(k),
            amount
        )

        group_index += 1

        for child_rank in selected_ranks:

            child_id = base(k) + child_rank

            child = decode_int(child_id)

            children.add(child)

    if len(children) < 2:
        raise ValueError("Decoded invalid tree")

    return frozenset(children)


def decode(value):
    """
    Decode any supported ID representation.

    Returns:
        int       for atoms
        frozenset for internal nodes
    """

    integer_id = id_to_int(value)

    return decode_int(integer_id)


# ============================================================
# PART 7: CONVENIENCE FUNCTIONS
# ============================================================

def inspect_tree(tree):
    """Return useful information about a tree and its encoding."""

    canonical_tree = formalize(tree)

    integer_id = encode_int(canonical_tree)
    canonical_id = normalize(integer_id)

    return {
        "tree": tree_to_string(canonical_tree),
        "integer_id": integer_id,
        "canonical_id": canonical_id,
        "bitstring": id_to_bits(integer_id),
        "bit_length": len(id_to_bits(integer_id)),
        "leaf_count": leaf_count(canonical_tree),
        "internal_nodes": count_internal_nodes(canonical_tree)
    }


def count_internal_nodes(tree):
    """Count internal nodes in a canonical tree."""

    if isinstance(tree, int):
        return 0

    return 1 + sum(
        count_internal_nodes(child)
        for child in tree
    )


def clear_caches():
    """Clear all cached numerical calculations."""

    count.cache_clear()
    base.cache_clear()
    leaf_count.cache_clear()

def Tests():
    
    print("STRUCTURE COUNTS")
    
    for n in range(1, 7):
        print(f"{n} leaves: {count(n):,} structures")

    print("\nENCODING TESTS")

    examples = [
        ATOM_NAMES[0],
        f"{{{ATOM_NAMES[0]},{ATOM_NAMES[1]}}}",
        f"{{{ATOM_NAMES[0]},{ATOM_NAMES[1]},{ATOM_NAMES[2]}}}",
        f"{{{ATOM_NAMES[0]},{{{ATOM_NAMES[1]},{ATOM_NAMES[2]}}}}}",
        f"{{{ATOM_NAMES[0]},{{{ATOM_NAMES[1]},{ATOM_NAMES[2]}}},"
        f"{{{ATOM_NAMES[3]},{ATOM_NAMES[4]}}}}}",
        f"{{{{{ATOM_NAMES[0]},{ATOM_NAMES[1]}}},"
        f"{{{ATOM_NAMES[2]},{ATOM_NAMES[3]}}}}}",
        f"{{{{{ATOM_NAMES[0]},{ATOM_NAMES[1]}}},"
        f"{{{ATOM_NAMES[2]},{{{ATOM_NAMES[3]},{ATOM_NAMES[4]}}}}}}}"
    ]

    for example in examples:

        tree = formalize(example)

        encoded = encode(tree)

        decoded = decode(encoded)

        assert decoded == tree

        print(
            f"{example:30} "
            f"-> {encoded:15} "
            f"-> {tree_to_string(decoded)}"
        )

    print("\nNORMALIZATION TESTS")

    test_ids = [
        0,
        1,
        8,
        36,
        "36",
        "0x8",
        "bin:001",
        "3:2",
        "hex:24"
    ]

    for value in test_ids:

        canonical = normalize(value)

        recovered = id_to_int(canonical)

        print(
            f"{str(value):12} "
            f"-> {canonical:12} "
            f"-> {recovered}"
        )

        assert normalize(recovered) == canonical

    print("\nROUND-TRIP TESTS PASSED")


if __name__ == "__main__":

    # Tests()
    print("\n experiments:")
    tree_ID = normalize(input("insert ID: "))
    tree = decode(tree_ID)
    print(tree_to_string(tree))
    
    
