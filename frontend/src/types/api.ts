export interface ApiError {
  message: string;
  statusCode?: number;
  details?: any;
}

export interface PaginationParams {
  skip?: number;
  limit?: number;
}
