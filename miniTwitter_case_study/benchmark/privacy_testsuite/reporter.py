from datetime import datetime
import os.path, os
import re

import pandas as pd
from pandas.api.types import is_numeric_dtype
import matplotlib.pyplot as plt
import matplotlib
from tqdm import tqdm
import pwd

import csv
from matplotlib.backends.backend_agg import FigureCanvasAgg

plt.rcParams.update({'text.usetex': True,
                     'font.family': 'serif',
                     'font.serif': 'Times',
                     'font.size': 15,
                     'savefig.dpi': 300})

class Reporter:

    def __init__(self, title, data, dep_vars=None, indep_vars=None):
        self.title = title
        if type(data) is str:
            self.folder = data
            self.data = pd.read_csv(os.path.join(self.folder, "report.csv"), header=0)
            vars_ = list(self.data.columns)
            if type(dep_vars) is int:
                self.dep_vars = vars_[-dep_vars:]
                self.indep_vars = vars_[:-dep_vars]
            else:
                self.dep_vars = [v for v in vars_ if v[0] == "t"]
                self.indep_vars = [v for v in vars_ if v[0] != "t"]
        else:
            self.data = pd.DataFrame(data)
            self.dep_vars = dep_vars
            self.indep_vars = indep_vars
            self.folder = None

    def dep_var_name(self, v):
        if v == "t":
            return "Latency"

    def _folder(self, root_folder, policy):
        print(f"Root folder for _folder: {root_folder}")
        if self.folder is None:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            folder = os.path.join(root_folder, f"{self.title}_{timestamp}_{policy}")
            print(f"Created folder: {folder}")

            if not os.path.exists(folder):
                os.mkdir(folder)
            self.folder = folder
            print(f"returning folder: {folder}")
            return folder
        else:
            print(f"Using existing folder: {self.folder}")
            return self.folder

    def save(self, root_folder, policy):
        print(f"save has root folder: {root_folder}")
        try:
            # Convert to absolute path
            abs_root_folder = os.path.abspath(root_folder)
            full_path = os.path.join(self._folder(abs_root_folder, policy), "report.csv")
            print(f"Full path for CSV: {full_path}")
            if not isinstance(self.data, pd.DataFrame) or self.data.empty:
                print("Error: No data to save")
                return
            print("DataFrame head:")
            print(self.data.head())
            with open(full_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(self.data.columns)
                writer.writerows(self.data.values)
            # self.data.to_csv(full_path, index=False)
            print(f"Successfully wrote to {full_path}")
        except Exception as e:
            print(f"Error writing CSV: {e}")
            
    def build_graph(self, title, xlabel, ylabels, x, y, baseline_y):
        fig, ax = plt.subplots(figsize=(10,3))
        fig.suptitle(title)
        ax.set_xlabel(xlabel)
        ax.set_xscale('log')
        ax.set_ylabel('Time (s)')
        #print(y)
        #ax.set_ylim(0, max(y)*1.1)
        ax.stackplot(x, [y[col] for col in y.columns[::-1]], labels=map(self.dep_var_name, ylabels[::-1]))
        tot = None
        for col in y.columns[::-1]:
            if tot is None:
                tot = y[col]
            else:
                tot += y[col]
            ax.plot(x, tot, color='black', marker='o')
        if baseline_y is not None:
            ax.plot(x, baseline_y, color='black', linestyle='dashed',
                    marker='s', label='Latency (baseline)')
        df = pd.DataFrame()
        df["Latency"] = (y*1000).astype(int)
        if baseline_y is not None:
            df["Latency (baseline)"] = (baseline_y*1000).astype(int)
            df["Overhead"] = (df["Latency"] / df["Latency (baseline)"]).apply(lambda x: "{:.1f}".format(x))
        df.index = x
        print(f"title {title}")
        print(f"df {df}")
        print(f"fig {fig}")
        # fig.tight_layout()
        print(f"fig after ttight {fig}")
        return fig
    
    def generate(self, root_folder, create_folder=True, baseline_folder=None, **kwargs):
        self.folder = self._folder(root_folder)
        print(f"self.folder {self.folder}")
        if baseline_folder:
            print(f"self.baseline_folder {baseline_folder}")
            # baseline_data = pd.read_csv(os.path.join(baseline_folder, "report.csv"), header=0)
            with open(os.path.join(baseline_folder, "report.csv"), 'r') as f:
                reader = csv.DictReader(f)
                baseline_data = [row for row in reader]
            print("read basline_data with pd")
        for indep_var in tqdm(self.indep_vars):
            try:
                print(f"self.indep_vars {self.indep_vars}")
                other_indep_vars = [v for v in self.indep_vars if v != indep_var]
                # print(f"Grouped data: {self.data.groupby(other_indep_vars).groups}")
                grouped = self.data.groupby(other_indep_vars).groups
                # print(f"grouped {grouped}")
                # print(f"Type of grouped: {type(grouped)}")
                # print(f"Is grouped iterable: {hasattr(grouped, '__iter__')}")
                grouped_dict = dict(self.data.groupby(other_indep_vars).groups)
                #  for vals, gdf in self.data.groupby(other_indep_vars):
                for vals, indices in grouped_dict.items():
                    gdf = self.data.iloc[indices]
                    # print(f"vals {vals} gdf shape {gdf.shape}")
                    vals = vals if type(vals) is tuple else [vals]
                    # print(f"Processing group with values: {vals}")

                    # print(f"Keyword arguments: {kwargs.items()}")
                    vals_str = ", ".join([f"{a} = {b}" for (a, b) in list(zip(other_indep_vars, vals)) + list(kwargs.items())])
                    # print(f"vals {vals} vals_str {vals_str}")
                    gdf2 = gdf.groupby(indep_var)[self.dep_vars].mean().reset_index()
                    # print(f"gdf2 {gdf2}")
                    if baseline_folder:
                        other_indep_vars2 = [var for var in other_indep_vars
                                            if var in baseline_data.columns]
                        vals2 = [val for (i, val) in enumerate(vals)
                                if other_indep_vars[i] in baseline_data.columns]
                        bs = baseline_data[(baseline_data[other_indep_vars2] == vals2).all(axis=1)]
                        if indep_var not in bs.columns:
                            bs = None
                        else:
                            bs = bs.groupby(indep_var)['t'].mean().reset_index()
                            bs = bs['t'].loc[gdf2.index]
                    else:
                        bs = None
                    if gdf2.shape[0] > 1 and is_numeric_dtype(gdf2[indep_var]):
                        print(f"creating figure for gdf2{gdf2}\n")
                        fig = self.build_graph(vals_str, indep_var, self.dep_vars,
                                            list(gdf2[indep_var]), gdf2[self.dep_vars], bs)
                        plt.legend(loc='upper left')
                        # fig.savefig(os.path.join(self.folder, vals_str + ".png"))
                        
                        try:
                            filename = os.path.join(self.folder, vals_str + ".png")
                            counter = 1
                            s_vals_str = self.sanitize_filename(vals_str)
                            base_filename = f"{s_vals_str}.png"
                            filename = os.path.join(self.folder, base_filename)
                            print(f"s_str {s_vals_str}")
                            while os.path.exists(filename):
                                filename = os.path.join(self.folder, f"{s_vals_str}_{counter}.png")
                                counter += 1
                            print(f"attempting saving figure to {filename} with folder as {self.folder} and vals as {s_vals_str}")
                            print(f"Current working directory: {os.getcwd()}")
                            print(f"Does folder exist? {os.path.exists(self.folder)}")
                            print(f"Output folder permissions: {oct(os.stat('output').st_mode)[-3:]}")
                            print(f"Current user ID: {os.getuid()}")
                            # file_stat = os.stat(filename)
                            # owner = pwd.getpwuid(file_stat.st_uid).pw_name
                            # print(f"File owner: {owner}")
                            canvas = FigureCanvasAgg(fig)
                            canvas.draw()
                            with open(filename, 'wb') as f:
                            # plt.show()
                                canvas.print_png(f)


                            print(f"saved figure to {filename}")
                        except Exception as e:
                            print(f"Error saving figure: {e}")
                            import traceback
                            traceback.print_exc()
                        plt.close()

                    elif gdf2.shape[0] > 1:
                        df = pd.DataFrame()

                        df["Latency"] = gdf2[self.dep_vars]*1000
                        if bs is not None:
                            df["Latency (baseline)"] = bs*1000
                            df["Overhead"] = (df["Latency"] / df["Latency (baseline)"]).apply(lambda x: "{:.1f}".format(x))
                            df["Latency (baseline)"] = df["Latency (baseline)"].astype(int)
                        df["Latency"] = df["Latency"].astype(int)
                        df.index = list(gdf2[indep_var])
                        print(vals_str)
                        print(df)
                    
                print(f"Finished processing for {indep_var}")
            except Exception as e:
                print(f"Error processing {indep_var}: {e}")
        print(f"Finished processing generate")
        return

    def sanitize_filename(self, filename):
        filename = filename.replace(' ', '_')
        return re.sub(r'[^\w\-_\. ]', '_', filename)


                    
            
                
