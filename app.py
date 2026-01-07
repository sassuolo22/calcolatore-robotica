import streamlit as st
import sympy as sp

# Configurazione della pagina
st.set_page_config(page_title="Robotics Calc", page_icon="🤖", layout="wide")

# --- FUNZIONI DI UTILITÀ ---

def parse_expr(text_input):
    """
    Interpreta l'input gestendo virgole, decimali e frazioni.
    """
    if not text_input or not text_input.strip():
        return sp.Integer(0)
    
    text_clean = text_input.replace(",", ".")
    
    try:
        expr = sp.sympify(text_clean)
        # Converte decimali in razionali per aiutare la semplificazione (0.5 -> 1/2)
        expr = sp.nsimplify(expr, tolerance=1e-10, rational=True)
        return expr
    except Exception:
        return sp.sympify(text_clean)

def clean_latex(expr):
    """
    Formatta l'output per la robotica (S/C).
    """
    lat = sp.latex(expr)
    # Sostituzioni S/C
    lat = lat.replace(r"\sin", "S").replace(r"\cos", "C")
    lat = lat.replace(r"\operatorname{sin}", "S").replace(r"\operatorname{cos}", "C")
    lat = lat.replace(r"\operatorname{S}", "S").replace(r"\operatorname{C}", "C")
    # Pulizia numeri float
    lat = lat.replace("1.0 ", "1 ").replace("0.0 ", "0 ")
    return lat

def get_symbolic_matrix(rows, cols, key_prefix, default_identity=True):
    matrix_vals = []
    for r in range(rows):
        cols_ui = st.columns(cols)
        row_vals = []
        for c in range(cols):
            def_val = "1" if (r == c and default_identity) else "0"
            with cols_ui[c]:
                val = st.text_input(
                    f"R{r}C{c}", 
                    value=def_val, 
                    key=f"{key_prefix}_{r}_{c}", 
                    label_visibility="collapsed"
                )
                # Semplificazione immediata per matrici generiche
                row_vals.append(parse_expr(val).simplify())
        matrix_vals.append(row_vals)
    return sp.Matrix(matrix_vals)

# --- INTERFACCIA UTENTE ---

st.title("🤖 Calcolatore Simbolico Robotica")

with st.sidebar:
    st.header("Modalità Operativa")
    mode = st.radio(
        "Seleziona Funzione:",
        ["Cinematica DH (Robot)", "Moltiplicazione Matrici Generiche"]
    )
    
    st.divider()
    st.markdown("**Guida Sintassi:**")
    st.markdown("- **Pi Greco:** scrivi `pi` (es. `pi/2`)")
    st.markdown("- **Variabili:** `t1` ($\theta_1$), `d1`, `a1`")
    st.markdown("- **Output:** S = Seno, C = Coseno")

# --- MODALITÀ 1: CINEMATICA DENAVIT-HARTENBERG ---
if mode == "Cinematica DH (Robot)":
    st.subheader("Calcolo Matrice di Trasformazione $^0T_n$")
    st.info("Ordine parametri: **d**, **theta**, **a**, **alpha**")
    
    n_links = st.number_input("Numero di Link/Giunti", min_value=1, max_value=10, value=2)
    
    # Intestazioni
    col_h1, col_h2, col_h3, col_h4 = st.columns(4)
    col_h1.markdown("**d (offset Z)**")
    col_h2.markdown("**Theta $\\theta$ (rot Z)**")
    col_h3.markdown("**a (lunghezza X)**")
    col_h4.markdown("**Alpha $\\alpha$ (rot X)**")

    dh_params = []
    
    for i in range(1, n_links + 1):
        c1, c2, c3, c4 = st.columns(4)
        
        # Default values
        def_d = "0"
        def_theta = f"t{i}"
        def_a = f"a{i}"
        def_alpha = "0"

        with c1:
            d_val = st.text_input(f"d_{i}", value=def_d, key=f"d_{i}", label_visibility="collapsed")
        with c2:
            t_val = st.text_input(f"t_{i}", value=def_theta, key=f"t_{i}", label_visibility="collapsed")
        with c3:
            a_val = st.text_input(f"a_{i}", value=def_a, key=f"a_{i}", label_visibility="collapsed")
        with c4:
            al_val = st.text_input(f"al_{i}", value=def_alpha, key=f"al_{i}", label_visibility="collapsed")
            
        dh_params.append({'d': d_val, 'theta': t_val, 'a': a_val, 'alpha': al_val})

    st.markdown("---")
    
    # Sezione Vettore
    use_vector = st.checkbox("Moltiplicare per un vettore finale?", value=False)
    vector_vals = ["0", "0", "0"]
    if use_vector:
        st.caption("Inserisci le coordinate rispetto all'ultimo frame:")
        vc1, vc2, vc3 = st.columns(3)
        vector_vals[0] = vc1.text_input("X", "px")
        vector_vals[1] = vc2.text_input("Y", "py")
        vector_vals[2] = vc3.text_input("Z", "pz")

    if st.button("Calcola", type="primary"):
        try:
            T_totale = sp.eye(4)
            
            for p in dh_params:
                # Parsing
                d = parse_expr(p['d'])
                theta = parse_expr(p['theta'])
                a = parse_expr(p['a'])
                alpha = parse_expr(p['alpha'])
                
                # Calcolo Trigonometria (con simplify immediato per cos(pi/2)=0)
                c_theta = sp.cos(theta).simplify()
                s_theta = sp.sin(theta).simplify()
                c_alpha = sp.cos(alpha).simplify()
                s_alpha = sp.sin(alpha).simplify()
                
                # Matrice DH (Uso variabili sicure c_theta/s_theta)
                H = sp.Matrix([
                    [c_theta, -s_theta*c_alpha,  s_theta*s_alpha, a*c_theta],
                    [s_theta,  c_theta*c_alpha, -c_theta*s_alpha, a*s_theta],
                    [0,        s_alpha,          c_alpha,         d],
                    [0,        0,                0,               1]
                ])
                
                # Semplifica la singola matrice prima di moltiplicare
                H = sp.simplify(H)
                T_totale = T_totale * H
            
            # Semplificazione Finale (trigsimp per raccogliere C(t1+t2))
            st.caption("Elaborazione e semplificazione...")
            T_final = sp.trigsimp(T_totale)
            
            st.success("Matrice di Trasformazione Complessiva:")
            st.latex(clean_latex(T_final))
            
            if use_vector:
                # Vettore omogeneo 4x1
                V_in = sp.Matrix([[parse_expr(v)] for v in vector_vals] + [[1]])
                # Semplifica input vettore
                V_in = sp.simplify(V_in)
                
                V_out = T_final * V_in
                V_out = sp.trigsimp(V_out)
                
                st.info("Vettore Trasformato (Coordinate Omogenee):")
                st.latex(r"\begin{bmatrix} x \\ y \\ z \\ w \end{bmatrix} = " + clean_latex(V_out))
                
        except Exception as e:
            st.error(f"Errore nel calcolo: {e}")

# --- MODALITÀ 2: MATRICI GENERICHE ---
else:
    st.subheader("Moltiplicazione Catena di Matrici")
    st.markdown("Inserisci matrici simboliche $4 \\times 4$.")
    
    num_matrices = st.number_input("Quante matrici?", min_value=2, max_value=6, value=2)
    
    matrices_list = []
    
    for i in range(num_matrices):
        with st.expander(f"Matrice {i+1}", expanded=True):
            M = get_symbolic_matrix(4, 4, key_prefix=f"mat_{i}")
            matrices_list.append(M)
    
    if st.button("Moltiplica Matrici", type="primary"):
        try:
            Result = sp.eye(4)
            expr_str = ""
            
            for i, M in enumerate(matrices_list):
                Result = Result * M
                expr_str += f"M_{{{i+1}}} \\cdot "
            
            expr_str = expr_str[:-7]
            st.markdown("### Risultato:")
            st.latex(f"{expr_str} = ")
            
            Result = sp.trigsimp(Result)
            st.latex(clean_latex(Result))
            
        except Exception as e:
            st.error(f"Errore: {e}")
