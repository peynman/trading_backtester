import sys
import pandas as pd

def get_flatten_data(y):
    out = {}

    def flatten_data(x, name=""):
        if type(x) is dict:
            for a in x:
                flatten_data(x[a], name + a + "_")
        else:
            out[name[:-1]] = x

    flatten_data(y)
    return out

def load_standard_dataframe(csv_filename, tz = 'US/EASTERN'):
    df = pd.read_csv(csv_filename, delimiter=",")
    required_columns = ["<HIGH>", "<LOW>", "<OPEN>", "<CLOSE>"]
    for col in required_columns:
        if col not in df.columns:
            print(
                f"Error: Input file '{csv_filename}' is missing required column: {col}",
                file=sys.stderr,
            )
            return None  # Return None to indicate an error
    df["<DATETIME>"] = pd.to_datetime(df["<DATETIME>"], utc=True)
    df.set_index("<DATETIME>", inplace=True)
    if tz:
        df.index = df.index.tz_convert(tz)
    return df

def load_unprepared_dataframe_daily(csv_filename):
    df = pd.read_csv(csv_filename, delimiter="\t")
    required_columns = ["<DATE>", "<HIGH>", "<LOW>", "<OPEN>", "<CLOSE>"]
    for col in required_columns:
        if col not in df.columns:
            print(
                f"Error: Input file '{csv_filename}' is missing required column: {col}",
                file=sys.stderr,
            )
            return None  # Return None to indicate an error
    df["<DATETIME>"] = pd.to_datetime(df["<DATE>"])
    df["<DATE>"] = pd.to_datetime(df["<DATE>"])
    df.set_index("<DATETIME>", inplace=True)
    return df


def load_unprepared_dataframe(csv_filename, timezone='+02:00'):
    df = pd.read_csv(csv_filename, delimiter="\t")
    required_columns = ["<DATE>", "<TIME>", "<HIGH>", "<LOW>", "<OPEN>", "<CLOSE>"]
    for col in required_columns:
        if col not in df.columns:
            print(
                f"Error: Input file '{csv_filename}' is missing required column: {col}",
                file=sys.stderr,
            )
            return None  # Return None to indicate an error
    df["<DATETIME>"] = pd.to_datetime(
        df["<DATE>"] + " " + df["<TIME>"] + timezone, utc=False
    )
    df.set_index("<DATETIME>", inplace=True)
    df["<DATE>"] = pd.to_datetime(df["<DATE>"])
    df["<TIME_ONLY>"] = df.index.time
    return df


def prepend_to_file(filename, content):
    with open(filename, "r+") as f:
        content = f.read()
        f.seek(0, 0)
        f.write(content.rstrip("\r\n") + "\n" + content)
