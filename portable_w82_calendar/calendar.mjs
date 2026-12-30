class ExecRefused extends Error {}
// Fixed local calendar schemas and handlers. No user-supplied schema or external actions.
const W82_CALENDAR=(()=>{
const specs=[
  {
    "name": "calendar.period",
    "description": "Locate a date in its ISO week and fiscal quarter, naming the fiscal year by its ending calendar year.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "day": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "fiscal_start_month": {
          "type": "integer",
          "minimum": 1,
          "maximum": 12
        }
      },
      "required": [
        "day",
        "fiscal_start_month"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "weekday": {
          "type": "string"
        },
        "iso_week": {
          "type": "integer"
        },
        "iso_year": {
          "type": "integer"
        },
        "day_of_year": {
          "type": "integer"
        },
        "fiscal_year": {
          "type": "integer"
        },
        "fiscal_quarter": {
          "type": "integer"
        },
        "quarter_start": {
          "type": "string"
        },
        "quarter_end": {
          "type": "string"
        }
      },
      "required": [
        "weekday",
        "iso_week",
        "iso_year",
        "day_of_year",
        "fiscal_year",
        "fiscal_quarter",
        "quarter_start",
        "quarter_end"
      ],
      "additionalProperties": false
    },
    "example": {
      "day": "2021-01-01",
      "fiscal_start_month": 7
    }
  },
  {
    "name": "calendar.elapsed",
    "description": "Decompose elapsed calendar time into complete years, months and remaining days using clamped start-day anniversaries.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "end": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        }
      },
      "required": [
        "start",
        "end"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "days": {
          "type": "integer"
        },
        "years": {
          "type": "integer"
        },
        "months": {
          "type": "integer"
        },
        "remaining_days": {
          "type": "integer"
        },
        "last_anniversary": {
          "type": "string"
        }
      },
      "required": [
        "days",
        "years",
        "months",
        "remaining_days",
        "last_anniversary"
      ],
      "additionalProperties": false
    },
    "example": {
      "start": "2024-02-29",
      "end": "2025-03-03"
    }
  },
  {
    "name": "calendar.business_span",
    "description": "Count working days in a half-open date range with a custom ISO workweek, excluding only active-day holidays.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "end": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "weekdays": {
          "type": "array",
          "items": {
            "type": "integer",
            "minimum": 1,
            "maximum": 7
          },
          "minItems": 1,
          "maxItems": 7
        },
        "holidays": {
          "type": "array",
          "items": {
            "type": "string",
            "minLength": 10,
            "maxLength": 10
          },
          "minItems": 0,
          "maxItems": 240
        }
      },
      "required": [
        "start",
        "end",
        "weekdays",
        "holidays"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "workdays": {
          "type": "integer"
        },
        "calendar_days": {
          "type": "integer"
        },
        "rest_days": {
          "type": "integer"
        },
        "holidays": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      },
      "required": [
        "workdays",
        "calendar_days",
        "rest_days",
        "holidays"
      ],
      "additionalProperties": false
    },
    "example": {
      "start": "2028-02-28",
      "end": "2028-03-06",
      "weekdays": [
        1,
        2,
        3,
        4,
        5
      ],
      "holidays": [
        "2028-02-29"
      ]
    }
  },
  {
    "name": "calendar.due_date",
    "description": "Move by signed business days excluding the start. A zero offset preserves the original date.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "offset": {
          "type": "integer",
          "minimum": -3000,
          "maximum": 3000
        },
        "weekdays": {
          "type": "array",
          "items": {
            "type": "integer",
            "minimum": 1,
            "maximum": 7
          },
          "minItems": 1,
          "maxItems": 7
        },
        "holidays": {
          "type": "array",
          "items": {
            "type": "string",
            "minLength": 10,
            "maxLength": 10
          },
          "minItems": 0,
          "maxItems": 240
        }
      },
      "required": [
        "start",
        "offset",
        "weekdays",
        "holidays"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "date": {
          "type": "string"
        },
        "weekday": {
          "type": "string"
        },
        "elapsed_days": {
          "type": "integer"
        },
        "skipped": {
          "type": "integer"
        }
      },
      "required": [
        "date",
        "weekday",
        "elapsed_days",
        "skipped"
      ],
      "additionalProperties": false
    },
    "example": {
      "start": "2028-02-25",
      "offset": 2,
      "weekdays": [
        1,
        2,
        3,
        4,
        5
      ],
      "holidays": [
        "2028-02-29"
      ]
    }
  },
  {
    "name": "calendar.monthly_weekday",
    "description": "Expand a monthly ordinal weekday rule, skipping nonexistent fifth weekdays. Ordinal -1 means the last occurrence.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "end": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "weekday": {
          "type": "integer",
          "minimum": 1,
          "maximum": 7
        },
        "ordinal": {
          "type": "integer",
          "minimum": -1,
          "maximum": 5
        }
      },
      "required": [
        "start",
        "end",
        "weekday",
        "ordinal"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "dates": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "count": {
          "type": "integer"
        },
        "missing_months": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      },
      "required": [
        "dates",
        "count",
        "missing_months"
      ],
      "additionalProperties": false
    },
    "example": {
      "start": "2024-01-01",
      "end": "2024-04-01",
      "weekday": 1,
      "ordinal": 5
    }
  },
  {
    "name": "calendar.installments",
    "description": "Generate anchor-based monthly installment dates and apply following, preceding or modified-following business-day adjustments.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "first": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "count": {
          "type": "integer",
          "minimum": 1,
          "maximum": 240
        },
        "every_months": {
          "type": "integer",
          "minimum": 1,
          "maximum": 12
        },
        "preserve_month_end": {
          "type": "boolean"
        },
        "adjust": {
          "type": "string",
          "enum": [
            "following",
            "preceding",
            "modified_following"
          ]
        },
        "weekdays": {
          "type": "array",
          "items": {
            "type": "integer",
            "minimum": 1,
            "maximum": 7
          },
          "minItems": 1,
          "maxItems": 7
        },
        "holidays": {
          "type": "array",
          "items": {
            "type": "string",
            "minLength": 10,
            "maxLength": 10
          },
          "minItems": 0,
          "maxItems": 240
        }
      },
      "required": [
        "first",
        "count",
        "every_months",
        "preserve_month_end",
        "adjust",
        "weekdays",
        "holidays"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "dates": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "unadjusted": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "changes": {
          "type": "integer"
        }
      },
      "required": [
        "dates",
        "unadjusted",
        "changes"
      ],
      "additionalProperties": false
    },
    "example": {
      "first": "2024-01-31",
      "count": 3,
      "every_months": 1,
      "preserve_month_end": true,
      "adjust": "modified_following",
      "weekdays": [
        1,
        2,
        3,
        4,
        5
      ],
      "holidays": []
    }
  },
  {
    "name": "calendar.day_count",
    "description": "Compare Actual/360, Actual/365 Fixed, Actual/Actual ISDA and 30E/360 year fractions for a period.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "end": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        }
      },
      "required": [
        "start",
        "end"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "days": {
          "type": "integer"
        },
        "act_360": {
          "type": "number"
        },
        "act_365": {
          "type": "number"
        },
        "act_act_isda": {
          "type": "number"
        },
        "thirty_e_360": {
          "type": "number"
        }
      },
      "required": [
        "days",
        "act_360",
        "act_365",
        "act_act_isda",
        "thirty_e_360"
      ],
      "additionalProperties": false
    },
    "example": {
      "start": "2024-01-01",
      "end": "2025-01-01"
    }
  },
  {
    "name": "calendar.month_grid",
    "description": "Build a printable month matrix with selectable first weekday, special-date annotations and blank cells outside the month.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "day": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "starts_on": {
          "type": "integer",
          "minimum": 1,
          "maximum": 7
        },
        "notes": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "day": {
                "type": "string",
                "minLength": 10,
                "maxLength": 10
              },
              "note": {
                "type": "string",
                "minLength": 1,
                "maxLength": 100
              }
            },
            "required": [
              "day",
              "note"
            ],
            "additionalProperties": false
          },
          "minItems": 0,
          "maxItems": 60
        }
      },
      "required": [
        "day",
        "starts_on",
        "notes"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "month": {
          "type": "string"
        },
        "rows": {
          "type": "array"
        },
        "weeks": {
          "type": "integer"
        },
        "days": {
          "type": "integer"
        }
      },
      "required": [
        "month",
        "rows",
        "weeks",
        "days"
      ],
      "additionalProperties": false
    },
    "example": {
      "day": "2024-02-15",
      "starts_on": 1,
      "notes": [
        {
          "day": "2024-02-29",
          "note": "Field trip"
        }
      ]
    }
  },
  {
    "name": "calendar.timesheet",
    "description": "Total local clock shifts including overnight spans, rest breaks and ISO-week overtime assigned by shift start. Reject overlaps and ambiguous equal start and end times.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "shifts": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "day": {
                "type": "string",
                "minLength": 10,
                "maxLength": 10
              },
              "start": {
                "type": "string",
                "minLength": 5,
                "maxLength": 5
              },
              "end": {
                "type": "string",
                "minLength": 5,
                "maxLength": 5
              },
              "break_minutes": {
                "type": "integer",
                "minimum": 0,
                "maximum": 1439
              }
            },
            "required": [
              "day",
              "start",
              "end",
              "break_minutes"
            ],
            "additionalProperties": false
          },
          "minItems": 1,
          "maxItems": 240
        },
        "weekly_limit_minutes": {
          "type": "integer",
          "minimum": 1,
          "maximum": 10080
        }
      },
      "required": [
        "shifts",
        "weekly_limit_minutes"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "paid_minutes": {
          "type": "integer"
        },
        "regular_minutes": {
          "type": "integer"
        },
        "overtime_minutes": {
          "type": "integer"
        },
        "weeks": {
          "type": "array",
          "items": {
            "type": "object"
          }
        },
        "rows": {
          "type": "array"
        }
      },
      "required": [
        "paid_minutes",
        "regular_minutes",
        "overtime_minutes",
        "weeks",
        "rows"
      ],
      "additionalProperties": false
    },
    "example": {
      "shifts": [
        {
          "day": "2026-04-06",
          "start": "21:00",
          "end": "02:00",
          "break_minutes": 30
        },
        {
          "day": "2026-04-07",
          "start": "10:00",
          "end": "18:00",
          "break_minutes": 60
        }
      ],
      "weekly_limit_minutes": 600
    }
  },
  {
    "name": "calendar.project",
    "description": "Convert dated tasks with exclusive end dates into a relative project timeline and a labeled spreadsheet.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "tasks": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "label": {
                "type": "string",
                "minLength": 1,
                "maxLength": 32
              },
              "start": {
                "type": "string",
                "minLength": 10,
                "maxLength": 10
              },
              "end": {
                "type": "string",
                "minLength": 10,
                "maxLength": 10
              },
              "progress": {
                "type": "number",
                "minimum": 0,
                "maximum": 1
              }
            },
            "required": [
              "label",
              "start",
              "end",
              "progress"
            ],
            "additionalProperties": false
          },
          "minItems": 1,
          "maxItems": 40
        },
        "as_of": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        }
      },
      "required": [
        "tasks",
        "as_of"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "tasks": {
          "type": "array",
          "items": {
            "type": "object"
          }
        },
        "today": {
          "type": "integer"
        },
        "rows": {
          "type": "array"
        },
        "start": {
          "type": "string"
        },
        "end": {
          "type": "string"
        },
        "duration": {
          "type": "integer"
        }
      },
      "required": [
        "tasks",
        "today",
        "rows",
        "start",
        "end",
        "duration"
      ],
      "additionalProperties": false
    },
    "example": {
      "tasks": [
        {
          "label": "Review",
          "start": "2027-05-12",
          "end": "2027-05-15",
          "progress": 0.5
        }
      ],
      "as_of": "2027-05-13"
    }
  },
  {
    "name": "calendar.zone_times",
    "description": "Convert a UTC instant to local clock readings and ISO weekdays using the host time-zone database. Supports UTC and IANA zones, 2000–2037.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "utc": {
          "type": "string",
          "minLength": 17,
          "maxLength": 17
        },
        "zones": {
          "type": "array",
          "items": {
            "type": "string",
            "minLength": 1,
            "maxLength": 64
          },
          "minItems": 1,
          "maxItems": 24
        }
      },
      "required": [
        "utc",
        "zones"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "places": {
          "type": "array",
          "items": {
            "type": "object"
          }
        },
        "count": {
          "type": "integer"
        }
      },
      "required": [
        "places",
        "count"
      ],
      "additionalProperties": false
    },
    "example": {
      "utc": "2027-01-15T14:00Z",
      "zones": [
        "UTC"
      ]
    }
  },
  {
    "name": "calendar.resolve_local",
    "description": "Find every UTC instant for a local wall time, distinguishing gaps and repeated times at daylight-saving transitions.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "day": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "time": {
          "type": "string",
          "minLength": 5,
          "maxLength": 5
        },
        "zone": {
          "type": "string",
          "minLength": 1,
          "maxLength": 64
        }
      },
      "required": [
        "day",
        "time",
        "zone"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "status": {
          "type": "string"
        },
        "utc": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "offsets": {
          "type": "array",
          "items": {
            "type": "integer"
          }
        }
      },
      "required": [
        "status",
        "utc",
        "offsets"
      ],
      "additionalProperties": false
    },
    "example": {
      "day": "2027-01-15",
      "time": "07:45",
      "zone": "UTC"
    }
  },
  {
    "name": "calendar.meeting_options",
    "description": "Rank 15-minute UTC grid slots within every participant’s local weekday and office hours. Reject meetings crossing an offset change.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "first_day": {
          "type": "string",
          "minLength": 10,
          "maxLength": 10
        },
        "days": {
          "type": "integer",
          "minimum": 1,
          "maximum": 7
        },
        "duration_minutes": {
          "type": "integer",
          "minimum": 1,
          "maximum": 600
        },
        "people": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "name": {
                "type": "string",
                "minLength": 1,
                "maxLength": 36
              },
              "zone": {
                "type": "string",
                "minLength": 1,
                "maxLength": 64
              },
              "weekdays": {
                "type": "array",
                "items": {
                  "type": "integer",
                  "minimum": 1,
                  "maximum": 7
                },
                "minItems": 1,
                "maxItems": 7
              },
              "start": {
                "type": "string",
                "minLength": 5,
                "maxLength": 5
              },
              "end": {
                "type": "string",
                "minLength": 5,
                "maxLength": 5
              }
            },
            "required": [
              "name",
              "zone",
              "weekdays",
              "start",
              "end"
            ],
            "additionalProperties": false
          },
          "minItems": 2,
          "maxItems": 10
        },
        "limit": {
          "type": "integer",
          "minimum": 1,
          "maximum": 30
        },
        "require_match": {
          "type": "boolean"
        }
      },
      "required": [
        "first_day",
        "days",
        "duration_minutes",
        "people",
        "limit"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "slots": {
          "type": "array",
          "items": {
            "type": "object"
          }
        },
        "available": {
          "type": "integer"
        },
        "candidates": {
          "type": "integer"
        }
      },
      "required": [
        "slots",
        "available",
        "candidates"
      ],
      "additionalProperties": false
    },
    "example": {
      "first_day": "2026-05-07",
      "days": 1,
      "duration_minutes": 30,
      "people": [
        {
          "name": "Seattle",
          "zone": "UTC",
          "weekdays": [
            1,
            2,
            3,
            4,
            5
          ],
          "start": "08:00",
          "end": "17:00"
        },
        {
          "name": "London",
          "zone": "UTC",
          "weekdays": [
            1,
            2,
            3,
            4,
            5
          ],
          "start": "09:00",
          "end": "18:00"
        }
      ],
      "limit": 2
    }
  },
  {
    "name": "calendar.free_windows",
    "description": "Intersect a UTC planning horizon with busy intervals and minimum turnaround buffers to return free meeting windows.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "start": {
          "type": "string",
          "minLength": 17,
          "maxLength": 17
        },
        "end": {
          "type": "string",
          "minLength": 17,
          "maxLength": 17
        },
        "busy": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "start": {
                "type": "string",
                "minLength": 17,
                "maxLength": 17
              },
              "end": {
                "type": "string",
                "minLength": 17,
                "maxLength": 17
              }
            },
            "required": [
              "start",
              "end"
            ],
            "additionalProperties": false
          },
          "minItems": 0,
          "maxItems": 240
        },
        "buffer_minutes": {
          "type": "integer",
          "minimum": 0,
          "maximum": 1440
        },
        "minimum_minutes": {
          "type": "integer",
          "minimum": 1,
          "maximum": 10080
        }
      },
      "required": [
        "start",
        "end",
        "busy",
        "buffer_minutes",
        "minimum_minutes"
      ],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {
        "windows": {
          "type": "array",
          "items": {
            "type": "object"
          }
        },
        "available_minutes": {
          "type": "integer"
        },
        "longest_minutes": {
          "type": "integer"
        }
      },
      "required": [
        "windows",
        "available_minutes",
        "longest_minutes"
      ],
      "additionalProperties": false
    },
    "example": {
      "start": "2026-05-07T08:00Z",
      "end": "2026-05-07T18:00Z",
      "busy": [
        {
          "start": "2026-05-07T10:00Z",
          "end": "2026-05-07T11:00Z"
        }
      ],
      "buffer_minutes": 15,
      "minimum_minutes": 60
    }
  }
]
;
const manifest=Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s])));
const ops=Object.create(null);
const need=(c,m)=>{if(!c)throw new ExecRefused(m||"Invalid calendar arguments");};
const sum=a=>a.reduce((x,y)=>x+y,0);
function add(name,fn){need(Object.hasOwn(manifest,name)&&!Object.hasOwn(ops,name),"Unexpected calendar route");ops[name]=fn;}
function check(v,s,depth=0){
 need(depth<=24,"Calendar JSON nesting limit");
 const type=v===null?'null':Array.isArray(v)?'array':typeof v;
 const ts=Array.isArray(s.type)?s.type:s.type?[s.type]:null;
 let actual=type;
 if(type==='number'){need(Number.isFinite(v)&&Math.abs(v)<=1e300,"Nonfinite number");if(ts?.includes('integer')&&Number.isSafeInteger(v))actual='integer';}
 need(!ts||ts.includes(actual),"Calendar JSON type mismatch");
 if(s.enum)need(s.enum.includes(v),"Unexpected enum");
 if(type==='number')need(v>=(s.minimum??-1e300)&&v<=(s.maximum??1e300),"Calendar numeric bounds");
 else if(type==='string'){need(!/[\uD800-\uDFFF]/u.test(v),"Invalid Unicode");const n=[...v].length;need(n>=(s.minLength??0)&&n<=(s.maxLength??1000000),"Calendar text size");}
 else if(type==='array'){need(v.length>=(s.minItems??0)&&v.length<=(s.maxItems??50000),"Calendar list size");for(const x of v)check(x,s.items??{},depth+1);}
 else if(type==='object'){const props=s.properties??{},keys=Object.keys(v);need((s.required??[]).every(k=>Object.hasOwn(v,k)),"Missing calendar field");for(const k of keys){need(k.length<=256&&!['__proto__','constructor','prototype'].includes(k),"Unsupported object key");need(s.additionalProperties!==false||Object.hasOwn(props,k),"Extra calendar field");check(v[k],Object.hasOwn(props,k)?props[k]:{},depth+1);}}
 else need(type==='boolean'||type==='null',"Invalid JSON value");
}
// All Gregorian day arithmetic is UTC, independent of the device time zone.
{
const cmp=(a,b)=>a<b?-1:a>b?1:0,range=n=>Array.from({length:n},(_,i)=>i);
const DAY=86400000,make=(y,m,d)=>Date.UTC(y,m-1,d)/DAY;
const iso=d=>new Date(d*DAY).toISOString().slice(0,10);
const fields=d=>{const v=new Date(d*DAY);return [v.getUTCFullYear(),v.getUTCMonth()+1,v.getUTCDate()];};
const week=d=>new Date(d*DAY).getUTCDay()||7;
const names=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
const endMonth=d=>{const [y,m]=fields(d);return make(y,m+1,0);};
const mod=(x,n)=>((x%n)+n)%n;
function parse(s){
  need(/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(s),'Expected a calendar date YYYY-MM-DD');
  const [y,m,d]=s.split('-').map(Number),out=make(y,m,d);
  need(y>=1900&&y<=2199&&iso(out)===s,'Use valid dates in 1900–2199');
  return out;
}
function delta(start,end,limit=36525){
  const a=parse(start),b=parse(end),n=b-a;
  need(n>=0&&n<=limit,'Select an increasing date range within the supported horizon');
  return [a,b,n];
}
function shift(d,n,preserve=false){
  const [y,m,num]=fields(d),last=endMonth(make(y,m+n,1));
  return preserve&&d===endMonth(d)?last:Math.min(last,make(y,m+n,num));
}
function work(weekdays,holidays){
  need(new Set(weekdays).size===weekdays.length,'Choose each ISO weekday only once');
  const days=new Set(holidays.map(s=>parse(s)));
  need(days.size===holidays.length,'Repeated holiday');
  return d=>weekdays.includes(week(d))&&!days.has(d);
}
function minutes(s){
  need(/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/.test(s),'Expected HH:MM, 00:00 through 23:59');
  return Number(s.slice(0,2))*60+Number(s.slice(3));
}
add('calendar.period',({day,fiscal_start_month:start})=>{
  const d=parse(day),[y,m]=fields(d),fiscal=make(y-Number(m<start),start,1);
  const quarter=Math.floor(mod(m-start,12)/3)+1,q=shift(fiscal,(quarter-1)*3);
  const thursday=d+4-week(d),year=fields(thursday)[0];
  return {weekday:names[week(d)-1],iso_week:Math.floor((thursday-make(year,1,1))/7)+1,iso_year:year,
    day_of_year:d-make(y,1,1)+1,fiscal_year:fields(shift(fiscal,12)-1)[0],fiscal_quarter:quarter,
    quarter_start:iso(q),quarter_end:iso(shift(q,3)-1)};
});
add('calendar.elapsed',({start,end})=>{
  const [a,b,days]=delta(start,end,110000),[y1,m1]=fields(a),[y2,m2]=fields(b);
  let m=(y2-y1)*12+m2-m1;
  if(shift(a,m)>b)m--;
  const last=shift(a,m);
  return {days,years:Math.floor(m/12),months:m%12,remaining_days:b-last,last_anniversary:iso(last)};
});
add('calendar.business_span',({start,end,weekdays,holidays})=>{
  const [a,b,n]=delta(start,end);
  work(weekdays,holidays);
  const count=Math.floor(n/7)*weekdays.length+range(n%7).filter(i=>weekdays.includes(week(a+i))).length;
  const excluded=holidays.filter(s=>s>=start&&s<end&&weekdays.includes(week(parse(s)))).sort();
  return {workdays:count-excluded.length,calendar_days:n,rest_days:n-count,holidays:excluded};
});
add('calendar.due_date',({start,offset,weekdays,holidays})=>{
  const active=work(weekdays,holidays),sign=offset>=0?1:-1;
  let d=parse(start),pending=Math.abs(offset),n=0;
  while(pending){
    d+=sign;n++;
    const y=fields(d)[0];
    need(y>=1900&&y<=2199&&n<=23000,'Target date outside the supported horizon');
    if(active(d))pending--;
  }
  return {date:iso(d),weekday:names[week(d)-1],elapsed_days:n*sign,skipped:n-Math.abs(offset)};
});
add('calendar.monthly_weekday',({start,end,weekday,ordinal})=>{
  const [a,b]=delta(start,end,7305);
  need(ordinal!==0,'Choose 1 through 5 or -1');
  const dates=[],missing_months=[];
  for(let d=a-fields(a)[2]+1;d<b;d=shift(d,1)){
    const last=endMonth(d),x=ordinal===-1?last-mod(week(last)-weekday,7):d+mod(weekday-week(d),7)+(ordinal-1)*7;
    if(x>last)missing_months.push(iso(d).slice(0,7));
    else if(x>=a&&x<b)dates.push(iso(x));
  }
  return {dates,count:dates.length,missing_months};
});
add('calendar.installments',({first,count,every_months,preserve_month_end,adjust,weekdays,holidays})=>{
  const anchor=parse(first),active=work(weekdays,holidays),dates=[],unadjusted=[];
  for(let i=0;i<count;i++){
    const d=shift(anchor,i*every_months,preserve_month_end);
    unadjusted.push(iso(d));
    let x=d;
    if(adjust!=='preceding')while(!active(x))x++;
    if(adjust==='preceding'||adjust==='modified_following'&&fields(x)[1]!==fields(d)[1]){
      x=d;while(!active(x))x--;
    }
    need(fields(x)[0]>=1900&&fields(x)[0]<=2199&&(!dates.length||dates.at(-1)<iso(x)),'Adjusted dates overlap or exceed supported range');
    dates.push(iso(x));
  }
  return {dates,unadjusted,changes:dates.filter((a,i)=>a!==unadjusted[i]).length};
});
add('calendar.day_count',({start,end})=>{
  const [a,b,days]=delta(start,end,110000);
  let amount=0,current=a;
  while(current<b){
    const year=fields(current)[0],stop=make(year+1,1,1);
    amount+=(Math.min(b,stop)-current)/(stop-make(year,1,1));current=stop;
  }
  const [y,m,d]=fields(a),[t,s,p]=fields(b);
  const d360=(t-y)*360+30*(s-m)+Math.min(30,p)-Math.min(30,d);
  return {days,act_360:days/360,act_365:days/365,act_act_isda:amount,thirty_e_360:d360/360};
});
add('calendar.month_grid',({day,starts_on,notes})=>{
  const date=parse(day),d=date-fields(date)[2]+1,total=endMonth(d)-d+1;
  const headers=range(7).map(i=>names[(starts_on+i-1)%7]),pad=mod(week(d)-starts_on,7);
  const cells=Array(pad).fill('').concat(range(total).map(i=>String(i+1)));
  for(const r of notes){
    const t=parse(r.day);need(t>=d&&t<=endMonth(d),'A note belongs to a different month');
    cells[pad+t-d]+='\n'+r.note;
  }
  while(cells.length%7)cells.push('');
  const rows=[headers];
  for(let i=0;i<cells.length;i+=7)rows.push(cells.slice(i,i+7));
  return {month:day.slice(0,7),rows,weeks:cells.length/7,days:total};
});
add('calendar.timesheet',({shifts,weekly_limit_minutes})=>{
  let last=-Infinity;
  const rows=[['Shift starts','Paid minutes','Regular','Overtime']],groups=new Map();
  for(const r of shifts.slice().sort((a,b)=>cmp(a.day+a.start,b.day+b.start))){
    const d=parse(r.day),a=minutes(r.start),b=minutes(r.end);
    need(a!==b,'Use distinct shift start and end times');
    const stamp=d*1440+a;
    need(stamp>=last,'Shifts overlap');
    const duration=mod(b-a,1440),paid=duration-r.break_minutes;
    last=stamp+duration;
    need(paid>0,'Break must be shorter than the shift');
    const key=iso(d-week(d)+1);
    if(!groups.has(key))groups.set(key,{week_start:key,regular:0,overtime:0});
    const acc=groups.get(key),base=Math.min(paid,Math.max(0,weekly_limit_minutes-acc.regular));
    acc.regular+=base;acc.overtime+=paid-base;
    rows.push([r.day+' '+r.start,paid,base,paid-base]);
  }
  const weeks=[...groups.values()],regular=sum(weeks.map(w=>w.regular)),extra=sum(weeks.map(w=>w.overtime));
  return {paid_minutes:regular+extra,regular_minutes:regular,overtime_minutes:extra,weeks,rows};
});
add('calendar.project',({tasks,as_of})=>{
  const first=Math.min(...tasks.map(x=>parse(x.start))),last=Math.max(...tasks.map(x=>parse(x.end))),day=parse(as_of);
  need(day>=first,'Use an as-of day on or after the project starts');
  const out=[],rows=[['Task','Start','End (exclusive)','Duration in days','Percent complete']];
  for(const r of tasks){
    const [a,b,n]=delta(r.start,r.end);
    need(n>0,'Use a positive duration');
    out.push({label:r.label,start:a-first,end:b-first,progress:r.progress});
    rows.push([r.label,r.start,r.end,n,r.progress*100]);
  }
  return {tasks:out,today:day-first,rows,start:iso(first),end:iso(last),duration:last-first};
});

const stamp=t=>new Date(t*60000).toISOString().slice(0,16)+'Z';
function instant(s){
  need(s.length===17&&s[10]==='T'&&s[16]==='Z','Use UTC timestamps YYYY-MM-DDTHH:MMZ');
  return parse(s.slice(0,10))*1440+minutes(s.slice(11,16));
}
const safeTime=t=>{const y=new Date(t*60000).getUTCFullYear();need(y>=2000&&y<=2037,'Use 2000 through 2037 for zone conversion');};
function zoneObject(zone){
  if(zone==='UTC')return null;
  need(/^[A-Za-z]+(?:\/[A-Za-z0-9_+-]+){1,3}$/.test(zone),'Use UTC or an IANA place name');
  try{
    return new Intl.DateTimeFormat('en-US',{timeZone:zone,calendar:'gregory',numberingSystem:'latn',
      year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  }catch{need(false,'Time zone unavailable in this host. Check the IANA name or use UTC');}
}
function local(t,z){
  let day=Math.floor(t/1440),time=stamp(t).slice(11,16);
  if(z){
    const v=Object.fromEntries(z.formatToParts(t*60000).map(x=>[x.type,x.value]));
    day=make(+v.year,+v.month,+v.day);
    time=(v.hour==='24'?'00':v.hour)+':'+v.minute;
  }
  return {day:iso(day),time,weekday:week(day),offset_minutes:day*1440+minutes(time)-t};
}
add('calendar.zone_times',({utc,zones})=>{
  const t=instant(utc);safeTime(t);
  need(new Set(zones).size===zones.length,'Choose distinct zones');
  return {places:zones.map(zone=>({zone,...local(t,zoneObject(zone))})),count:zones.length};
});
add('calendar.resolve_local',({day,time,zone})=>{
  const wall=instant(day+'T'+time+'Z');safeTime(wall);
  const z=zoneObject(zone),offsets=new Set(),found=new Map();
  for(const t of [-2160,-720,0,720,2160])offsets.add(local(wall+t,z).offset_minutes);
  for(const offset of offsets){
    const t=wall-offset,v=local(t,z);
    if(v.day===day&&v.time===time)found.set(stamp(t),offset);
  }
  const utc=[...found.keys()].sort();
  return {status:['gap','unique','ambiguous'][utc.length],utc,offsets:utc.map(s=>found.get(s))};
});
add('calendar.meeting_options',({first_day,days,duration_minutes:duration,people,limit,require_match=false})=>{
  const start=instant(first_day+'T00:00Z');safeTime(start+days*1440);
  need(new Set(people.map(x=>x.name)).size===people.length,'Use distinct participant names');
  const roster=people.map(p=>{
    const lo=minutes(p.start),hi=minutes(p.end);
    need(lo<hi&&new Set(p.weekdays).size===p.weekdays.length,'Use increasing same-day hours and distinct weekdays');
    return {p,lo,hi,z:zoneObject(p.zone)};
  });
  const slots=[];
  for(let i=0;i<days*96;i++){
    const a=start+i*15,b=a+duration,places=[],deviations=[];
    for(const {p,lo,hi,z} of roster){
      const v=local(a,z),m=minutes(v.time);
      if(!p.weekdays.includes(v.weekday)||m<lo||m+duration>hi)break;
      const end=local(b,z);
      if(end.offset_minutes!==v.offset_minutes||v.day!==end.day)break;
      deviations.push(Math.abs(m*2+duration-lo-hi));
      places.push({name:p.name,day:v.day,start:v.time,end:end.time,zone:p.zone});
    }
    if(places.length===people.length)slots.push({start:stamp(a),end:stamp(b),local:places,worst_midpoint_minutes:Math.max(...deviations)/2,total_midpoint_minutes:sum(deviations)/2});
  }
  need(slots.length||!require_match,'No shared time found. Widen office hours, try a shorter meeting or change the first day');
  slots.sort((a,b)=>a.worst_midpoint_minutes-b.worst_midpoint_minutes||a.total_midpoint_minutes-b.total_midpoint_minutes||cmp(a.start,b.start));
  return {slots:slots.slice(0,limit),available:slots.length,candidates:days*96};
});
add('calendar.free_windows',({start,end,busy,buffer_minutes:pad,minimum_minutes:min})=>{
  const a=instant(start),b=instant(end);
  need(b>a&&b-a<=366*1440,'Use a positive horizon up to 366 days');
  let cursor=a;
  const windows=[];
  const spans=busy.map(r=>{
    const x=instant(r.start),y=instant(r.end);
    need(y>x,'Busy slots must have positive duration');
    return [x-pad,y+pad];
  }).sort((u,v)=>u[0]-v[0]||u[1]-v[1]);
  spans.push([b,b]);
  for(const [x,y] of spans){
    const stop=Math.min(b,x),minutes=stop-cursor;
    if(minutes>=min)windows.push({start:stamp(cursor),end:stamp(stop),minutes});
    cursor=Math.max(cursor,y);
  }
  return {windows,available_minutes:sum(windows.map(r=>r.minutes)),longest_minutes:Math.max(0,...windows.map(r=>r.minutes))};
});
}

need(Object.keys(ops).length===specs.length,"Calendar registry mismatch");
return {descriptions:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.description]))),fields:Object.freeze(Object.fromEntries(specs.map(s=>[s.name,s.inputSchema.required]))),compute(route,args){
  need(Object.hasOwn(ops,route),"Unknown calendar operation");
  check(args,manifest[route].inputSchema);
  need(new TextEncoder().encode(JSON.stringify(args)).length<=32768,"Calendar input size");
  const result=ops[route](args);
  check(result,manifest[route].outputSchema);
  need(new TextEncoder().encode(JSON.stringify(result)).length<=1000000,"Calendar output size");
  return result;
}};
})();
export const toolNames=Object.freeze(Object.keys(W82_CALENDAR.descriptions));
export const computeCalendar=(route,args)=>W82_CALENDAR.compute(route,args);
