from dataclasses import dataclass
from datetime import date
from pathlib import Path
import sqlite3, csv, math
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE = Path(__file__).resolve().parent
CATEGORIES = {'Food','Travel','Shopping','Education','Rent','Bills','Salary','Other'}
@dataclass
class Transaction:
    date: str
    type: str
    category: str
    amount: float
    description: str = ''
    def __post_init__(self):
        self.date = date.fromisoformat(self.date).isoformat()
        self.type = self.type.strip().lower()
        self.category = self.category.strip().title()
        self.amount = round(float(self.amount), 2)
        if self.type not in ('income','expense'): raise ValueError('Invalid transaction type')
        if self.category not in CATEGORIES: raise ValueError('Unknown category')
        if not math.isfinite(self.amount) or self.amount <= 0: raise ValueError('Amount must be positive and finite')
class Tracker:
    def __init__(self, path=BASE/'expenses.db'):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY, date TEXT, type TEXT, category TEXT, amount REAL, description TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS budgets (month TEXT PRIMARY KEY, amount REAL)')
        self.db.commit()
    def add(self,t):
        with self.db:
            return self.db.execute('INSERT INTO transactions(date,type,category,amount,description) VALUES (?,?,?,?,?)',tuple(vars(t).values())).lastrowid
    def edit(self,i,t):
        with self.db:
            if not self.db.execute('UPDATE transactions SET date=?,type=?,category=?,amount=?,description=? WHERE id=?',(*vars(t).values(),i)).rowcount: raise ValueError('Transaction not found')
    def delete(self,i):
        with self.db:
            if not self.db.execute('DELETE FROM transactions WHERE id=?',(i,)).rowcount: raise ValueError('Transaction not found')
    def records(self):
        return pd.read_sql_query('SELECT * FROM transactions ORDER BY date,id',self.db)
    def report(self,month):
        if date.fromisoformat(month+'-01').strftime('%Y-%m') != month: raise ValueError('Use YYYY-MM')
        d=self.records(); d=d[d.date.str.startswith(month)]
        income=round(d.loc[d.type=='income','amount'].sum(),2); expenses=round(d.loc[d.type=='expense','amount'].sum(),2)
        return income,expenses,round(income-expenses,2),d[d.type=='expense'].groupby('category').amount.sum()
    def budget(self,month,amount):
        self.report(month); amount=float(amount)
        if not math.isfinite(amount) or amount<=0: raise ValueError('Invalid budget')
        with self.db: self.db.execute('INSERT OR REPLACE INTO budgets VALUES (?,?)',(month,amount))
    def import_csv(self,path):
        with open(path,newline='',encoding='utf-8-sig') as f:
            rows=[Transaction(r['date'],r['type'],r['category'],r['amount'],r.get('description','')) for r in csv.DictReader(f)]
        with self.db:
            self.db.executemany('INSERT INTO transactions(date,type,category,amount,description) VALUES (?,?,?,?,?)',[tuple(vars(t).values()) for t in rows])
        return len(rows)
    def export(self,path): self.records().to_csv(path,index=False)
    def charts(self,month):
        _,_,_,cats=self.report(month)
        fig,ax=plt.subplots();
        if cats.empty: ax.text(.5,.5,'No expenses',ha='center')
        else: cats.plot.pie(ax=ax,autopct='%1.1f%%',ylabel='')
        ax.set_title('Expense distribution: '+month); fig.tight_layout(); fig.savefig(BASE/'categories.png'); plt.close(fig)
        d=self.records(); d=d[d.type=='expense']; fig,ax=plt.subplots()
        if d.empty: ax.text(.5,.5,'No expenses',ha='center')
        else: d.groupby(d.date.str[:7]).amount.sum().plot(ax=ax,marker='o')
        ax.set_title('Monthly spending trend'); ax.set_ylabel('INR'); fig.tight_layout(); fig.savefig(BASE/'trend.png'); plt.close(fig)
def read_transaction():
    print('Categories:', ', '.join(sorted(CATEGORIES)))
    return Transaction(input('Date (YYYY-MM-DD): '),input('Type (income/expense): '),input('Category: '),input('Amount (INR): '),input('Description: '))
def show_report(t,month):
    i,e,b,c=t.report(month)
    print(f'Month: {month}\nIncome: INR {i:.2f}\nExpenses: INR {e:.2f}\nBalance: INR {b:.2f}\nCategory-wise expenses:\n{c.to_string()}')
    row=t.db.execute('SELECT amount FROM budgets WHERE month=?',(month,)).fetchone()
    if row: print(f'Budget: INR {row[0]:.2f} | '+('WARNING: Budget exceeded' if e>row[0] else 'Within budget'))
def main():
    t=Tracker()
    try:
        while True:
            print('\n1 Add\n2 View\n3 Edit\n4 Delete\n5 Monthly report\n6 Generate charts\n7 Import CSV\n8 Export CSV\n9 Set budget\n0 Exit')
            try:
                c=input('Choice: ').strip()
                if c=='0': break
                if c=='1': print('Added ID:',t.add(read_transaction()))
                elif c=='2': print(t.records().to_string(index=False))
                elif c=='3': t.edit(int(input('ID: ')),read_transaction()); print('Updated')
                elif c=='4': t.delete(int(input('ID: '))); print('Deleted')
                elif c=='5': show_report(t,input('Month (YYYY-MM): '))
                elif c=='6': t.charts(input('Month (YYYY-MM): ')); print('Charts saved')
                elif c=='7': print('Imported:',t.import_csv(input('CSV path: ')))
                elif c=='8': t.export(BASE/'transactions_export.csv'); print('Exported')
                elif c=='9': t.budget(input('Month (YYYY-MM): '),input('Budget: ')); print('Budget saved')
                else: print('Invalid choice')
            except (ValueError,OSError,KeyError,sqlite3.Error) as e: print('Error:',e)
    except (EOFError,KeyboardInterrupt): print('\nExiting')
    finally: t.db.close()
if __name__=='__main__': main()
