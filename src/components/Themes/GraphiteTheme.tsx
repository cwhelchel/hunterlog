import { ThemeOptions } from "@mui/material";

// Neutral graphite grey with a teal accent
// Compact and dense, tight corners

export const GraphiteTheme = (): ThemeOptions => ({
    palette: {
        mode: 'dark',
        primary: { main: '#1687aa' },
        secondary: { main: '#fa566c' },
        background: { default: '#121212', paper: '#1e1e1e' },
        text: { primary: '#eeeeee', secondary: '#aaaaaa' },
        alert: {
            main: '#FFCA28',
            light: '#FFD95A',
            dark: '#C79A00',
            contrastText: '#262000',
        },
        timeNew: { main: '#2e7d32' },
        timeOld: { main: '#d32f2f' },
        timeAging: { main: '#f9a825' },
        timeBrandNew: { main: '#76ff03' },
        alertBackground: { default: '#1e1e1e', paper: '#121212' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#aacc11' },
    },
    typography: {
        fontFamily: '"Roboto", "Helvetica", "Arial", sans-serif',
        fontSize: 13,
        h2: { fontSize: '1.5rem', fontWeight: 500, letterSpacing: '-0.01em' },
        button: { textTransform: 'uppercase', fontWeight: 500, letterSpacing: '0.06em', fontSize: '0.75rem' },
    },
    shape: {
        borderRadius: 2,
    },
    components: {
        MuiButton: {
            defaultProps: {
                disableElevation: true,
                size: 'small',
            },
            styleOverrides: {
                root: {
                    padding: '4px 12px',
                },
            },
        },
        MuiPaper: {
            styleOverrides: {
                root: { backgroundImage: 'none' },
            },
        },
        MuiCard: {
            styleOverrides: {
                root: ({ theme }) => ({
                    border: `1px solid ${theme.palette.divider}`,
                    boxShadow: 'none',
                }),
            },
        },
    },
});
