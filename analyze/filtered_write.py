#!/usr/bin/python

# writes the filtered records into a raw/netto ASTERIX file, using the original record bytes
# input: jASTERIX client output with --print --print_indent -1 --add_record_data

import sys
import json
import struct
import argparse

from util.record_extractor import RecordExtractor
from util.common import find_value


# filter functions return True if record should be skipped
def filter_func(cat, record):
    if cat != 62:
        return True

    return find_value("040.Track Number", record) != 4592


class RecordWriter:
    def __init__(self, filename):
        self.__file = open(filename, 'wb')
        self.num_records = 0

    def write_record(self, cat, record):
        assert 'record_data' in record, 'record_data missing, use --add_record_data'

        record_bytes = bytes.fromhex(record['record_data'])

        # one data block per record: CAT (1 octet), LEN (2 octets), record
        self.__file.write(struct.pack('>BH', cat, 3 + len(record_bytes)))
        self.__file.write(record_bytes)
        self.num_records += 1

    def close(self):
        self.__file.close()


def main(argv):

    parser = argparse.ArgumentParser(description='ASTERIX filtered write to raw/netto file')
    parser.add_argument('--framing', help='Framing True or False', required=True)
    parser.add_argument('--output', help='Output raw/netto ASTERIX file', required=True)

    args = parser.parse_args()

    assert args.framing == 'True' or args.framing == 'False'
    framing = args.framing == 'True'

    writer = RecordWriter(args.output)

    record_extractor = RecordExtractor(framing, writer.write_record, filter_func)  # type: RecordExtractor

    for line in sys.stdin:
        if not line.startswith('{'):  # skip log lines
            continue

        record_extractor.find_records(json.loads(line))

    writer.close()

    print('wrote {} records to {}'.format(writer.num_records, args.output))


if __name__ == "__main__":
    main(sys.argv[1:])
