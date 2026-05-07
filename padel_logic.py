class PadelMatch:
    def __init__(self, match_id: str, num_sets: int = 3):
        self.match_id = match_id
        self.num_sets = num_sets
        self.sets_to_win = (num_sets // 2) + 1
        # Points: 0, 15, 30, 40, AD
        self.points = {1: '0', 2: '0'} 
        self.games = {1: 0, 2: 0}
        self.sets = {1: 0, 2: 0}
        
        self.tiebreak = False
        self.tiebreak_points = {1: 0, 2: 0}
        
        # State
        self.winner = None

    def get_state(self):
        return {
            "match_id": self.match_id,
            "num_sets": self.num_sets,
            "points": self.points,
            "games": self.games,
            "sets": self.sets,
            "tiebreak": self.tiebreak,
            "tiebreak_points": self.tiebreak_points,
            "winner": self.winner
        }

    def add_point(self, team: int):
        if self.winner:
            return

        other_team = 2 if team == 1 else 1

        if self.tiebreak:
            self.tiebreak_points[team] += 1
            if self.tiebreak_points[team] >= 7 and (self.tiebreak_points[team] - self.tiebreak_points[other_team]) >= 2:
                self.win_game(team)
            return

        # Normal padding scoring
        pts = self.points[team]
        opts = self.points[other_team]

        if pts == '0':
            self.points[team] = '15'
        elif pts == '15':
            self.points[team] = '30'
        elif pts == '30':
            self.points[team] = '40'
        elif pts == '40':
            if opts == '40':
                self.points[team] = 'AD'
            elif opts == 'AD':
                self.points[other_team] = '40' # Back to deuce
            else:
                self.win_game(team)
        elif pts == 'AD':
            self.win_game(team)

    def win_game(self, team: int):
        self.points = {1: '0', 2: '0'}
        self.tiebreak_points = {1: 0, 2: 0}
        self.tiebreak = False
        
        self.games[team] += 1
        
        other_team = 2 if team == 1 else 1
        
        # Win set logic
        if self.games[team] >= 6:
            diff = self.games[team] - self.games[other_team]
            if diff >= 2:
                self.win_set(team)
            elif self.games[team] == 6 and self.games[other_team] == 6:
                self.tiebreak = True
            elif self.games[team] == 7 and self.games[other_team] == 6:
                self.win_set(team) # Won by tiebreak in previous version if simplified, but here if won in tiebreak the games might go to 7-6

    def win_set(self, team: int):
        self.sets[team] += 1
        self.games = {1: 0, 2: 0}
        
        # Check if won match
        if self.sets[team] >= self.sets_to_win:
            self.winner = team
