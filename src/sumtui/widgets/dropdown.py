#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#pylint:disable=W0301
#  
#  Copyright 2018- William Martinez Bas <metfar@gmail.com>
#  
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 2 of the License, or
#  (at your option) any later version.
#  
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#  
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software
#  Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston,
#  MA 02110-1301, USA.
#  
#
#import warnings;
#warnings.filterwarnings("ignore", category=UserWarning);
"""Dropdown combobox with a shared sumUI selection model.

Use SPACE, ENTER, DOWN or mouse click to open. The popup is a sumTUI
Dialog/ListView, not an ad-hoc terminal menu. Section rows are not selectable.
""";
from rich.text import Text;
from sumui.selection_models import ComboModel;
from ..events import Key, MouseEvent;
from .base import Widget;
from .dialog import Dialog;
from .layout import VBox, HBox;
from .basic import Label;
from .forms import Button, TextInput;
from .listview import ListView;

class _OptionList(ListView):
    def move(self, delta):
        if not self.rows: return False;
        step=1 if int(delta)>=0 else -1;
        position=self.selected+int(delta);
        while 0<=position<len(self.rows) and self.rows[position].value is None:
            position+=step;
        if not 0<=position<len(self.rows): return False;
        return super().select(position);

    def select(self, index):
        if not self.rows: return False;
        target=max(0,min(len(self.rows)-1,int(index)));
        if self.rows[target].value is None:
            next_index=next((j for j in range(target+1,len(self.rows)) if self.rows[j].value is not None),None);
            if next_index is None:
                next_index=next((j for j in range(target-1,-1,-1) if self.rows[j].value is not None),None);
            if next_index is None: return False;
            target=next_index;
        return super().select(target);

    def activate(self):
        if self.current_value is None: return False;
        return super().activate();

class ComboBox(Widget):
    focusable=True;
    def __init__(self, options=(), value=None, on_change=None, width=None, theme=None,
                 app=None, rows=8, mode="selection", validator=None, texts=None, **model_options):
        super().__init__(theme=theme);
        self.model=ComboModel(options,value=value,mode=mode,validator=validator, **model_options);
        self.on_change=on_change;
        self.width=max(8,int(width or 38));
        self.app=app;
        self.rows=max(2,int(rows));
        self.invalid_message="";
        self.texts = dict(texts or {});

    @property
    def value(self): return self.model.value;

    @property
    def options(self):
        return [(item.label,item.value if item.selectable else None) for item in self.model.entries];

    @options.setter
    def options(self, options): self.set_entries(options);

    def set_entries(self, options):
        normalized=[];
        for item in options:
            if isinstance(item,(tuple,list)) and len(item)==2 and item[1] is None:
                normalized.append((str(item[0]),None,"heading"));
            else: normalized.append(item);
        self.model.set_entries(normalized);
        return self;

    def set_value(self, value, notify=True):
        previous=self.model.value;
        self.model.choose(value);
        self.invalid_message="";
        if notify and previous!=value and self.on_change is not None: self.on_change(value);
        return self;

    def open_popup(self):
        if self.app is None: return False;
        entries=list(self.model.entries);
        rows=[(item.label,item.value if item.selectable else None) for item in entries];
        listing=_OptionList(rows,title=self.texts.get("title", "Options"),on_activate=lambda value,_row: choose(value));
        status=Label(self.texts.get("help", "Search or select an option:"));
        def filter_options(query):
            filtered=self.model.popup_entries(query, self.texts.get("add", "+ Add {}"));
            listing.clear();
            for item in filtered:
                listing.add_row([item.label], value=item if item.kind == "add" else (item.value if item.selectable else None));
            first=next((index for index,row in enumerate(listing.rows) if row.value is not None),None);
            if first is not None: listing.select(first);
            status.text=self.texts.get("help", "Search or select an option:") if filtered or not query else self.texts.get("invalid", "No matching or valid option");
            return True;
        search=TextInput(value=str(self.value or "") if self.model.explicit_add else "",clear_on_first_edit=self.model.explicit_add,placeholder=self.texts.get("placeholder", "Type to search..."),width=max(20,self.width-8),on_change=filter_options);
        index=next((i for i,item in enumerate(entries) if item.selectable and item.value==self.value),0);
        listing.select(index);
        def dismiss():
            self.app.pop_modal();
            self.app.focus.set(self);
            return True;
        def choose(value=None):
            if value is None: value=listing.current_value;
            if value is None and self.model.mode in ("editable","extensible") and search.value.strip() and not self.model.explicit_add:
                value=search.value.strip();
            if value is None: return False;
            try:
                if getattr(value, "kind", None) == "add":
                    value=self.model.add(value.value);
                    if self.on_change is not None: self.on_change(value);
                else: self.set_value(value);
            except (TypeError,ValueError,OSError) as exc:
                self.invalid_message=str(exc);
                status.text=self.invalid_message;
                return False;
            return dismiss();
        if self.model.explicit_add:
            search.on_submit=lambda unused: choose();
        buttons=HBox(Button(self.texts.get("accept", "Select"),on_press=choose,default=True),Button(self.texts.get("cancel", "Cancel"),on_press=dismiss),ratios=[1,1]);
        popup=Dialog(VBox(status,search,listing,buttons,
                          sizes=[1,1,None,1]),title=self.texts.get("title", "Options"),width=max(32,self.width+8),
                     height=max(11,min(self.rows+8,26)),on_cancel=dismiss,shadow=True);
        self.app.push_modal(popup);
        self.app.focus.set(search if self.model.explicit_add else listing);
        return True;

    def handle_event(self,event):
        if isinstance(event,MouseEvent) and event.button=="left" and event.action=="press":
            return self.open_popup();
        key=getattr(event,"key","");
        if key in (Key.SPACE,Key.ENTER,Key.DOWN): return self.open_popup();
        return False;

    def __rich_console__(self,console,options):
        width=max(8,min(self.width,options.max_width));
        entry=next((item for item in self.model.entries if item.selectable and item.value==self.value),None);
        label=entry.label if entry is not None else str(self.value or "");
        from rich.cells import cell_len;
        while label and cell_len(label)>width-6: label=label[:-1];
        label=label+(" "*max(0,width-6-cell_len(label)));
        style=self.theme.style("control_focus" if self.focused else "input");
        yield Text("< "+label+" ▼ >",style=style,no_wrap=True,overflow="crop");
