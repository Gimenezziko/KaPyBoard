class Layout:
    def rectangle(self, total_columns, screen_width, start_y, column_height, start_column_index):
        if total_columns <= 0:
            return []
        columns_to_show = min(3, total_columns)
        board_width = (screen_width - (columns_to_show - 1)) // columns_to_show
        return [
            (start_column_index + slot, 2 + slot * (board_width + 1), start_y, board_width, column_height)
            for slot in range(columns_to_show)
        ]
