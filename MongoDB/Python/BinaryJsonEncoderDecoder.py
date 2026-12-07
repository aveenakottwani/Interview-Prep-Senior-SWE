# """
# In MongoDB, data is often stored in the form of BSON documents. BSON (Binary Javascript Object Notation) is simply a binary representation of JSON, which is a human-readable data format that’s commonly found on the web. A document is a set of key-value pairs, analogous to a map / dictionary in most programming languages.
#
# So, a BSON document is essentially a binary representation of a map. Our team builds tools that work with BSON documents, which means we often have to decode these documents into maps in our code.
#
# A BSON document is defined like so, where each \x value indicates a byte in hexadecimal notation (\x00 means 0, \x01 means 1, and so on):
#
# document  ::= element+ \x00        One or more elements
#
# element   ::= \x01 name int32      32-bit integer
#               | \x02 name \x00       Boolean "false"
#               | \x02 name \x01       Boolean "true"
#               | \x03 name document   A nested document
# • name      ::= (byte*) \x00         A sequence of bytes representing
#                                      the field name (always a valid
#                                      UTF-8 string)
# • int32     ::= (byte*4)             4 sequential bytes
#                                      (little endian)
# Here’s a simple example, where the BSON:
#
# \x01\x66\x6F\x6F\x00\xD2\x04\x00\x00\x02\x62\x61\x72\x00\x01\x00
# Would represent a JSON document that looks like this:
#
# {
#     "foo": 1234,
#     "bar": true
# }
# And each BSON byte corresponds like this to the JSON document:
#
# \x01      \x66 \x6F \x6F         \x00        \xD2 \x04 \x00 \x00
#   |         |    |    |            |                 |
# (int32)     f    o    o    (end field name)         1234
#
# \x02      \x62 \x61 \x72         \x00          \x01
#   |         |    |    |            |             |
# (bool)      b    a    r    (end field name)    true
#
# \x00
#   |
# (end document)
# Write a function that can decode a BSON document into a map in your language of choice. The input data will be given to you as a list of bytes in the language of your choice.
# """


def bson_to_json(bson_bytes: bytes) -> dict:
    result = {}
    i = 0
    length = len(bson_bytes)

    while i < length:
        # 1. Read Type Byte
        type_byte = bson_bytes[i] # b'\x01` will give value int=1
        i += 1

        if type_byte == 0:
            break

        # 2. Read Null-Terminated Key String
        # \x66\x6F\x6F\x00 -> f o o 0 <- this 0
        key_start = i
        while i < length and bson_bytes[i] != 0: #<- this 0
            i += 1
        # \x66\x6F\x6F\x00 -> f o o<- Key and  0 <- this 0
        key = bson_bytes[key_start:i].decode('utf-8')
        i += 1  # Skip the null terminator (\x00)

        # 3. Read Value based on Type Byte
        if type_byte == 1:
            # 32-bit Integer / Float (4-byte Little-Endian Integer in your example)
            # \xD2\x04\x00\x00 -> 0x000004D2 = 1234
            value = int.from_bytes(bson_bytes[i:i + 4], byteorder='little')
            i += 4
        elif type_byte == 2:
            # Boolean (1 byte)
            # \x01 -> True, \x00 -> False
            value = bson_bytes[i] != 0
            i += 1
        else:
            raise ValueError(f"Unknown BSON type byte: {type_byte}")

        result[key] = value

    return result


# --- Verification ---
example_bson = b'\x01\x66\x6F\x6F\x00\xD2\x04\x00\x00\x02\x62\x61\x72\x00\x01\x00'
print(bson_to_json(example_bson))
# Output: {'foo': 1234, 'bar': True}
